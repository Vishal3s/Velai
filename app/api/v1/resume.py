import os
import shutil
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.api.v1.auth import get_current_user
from app.models.domain import User, Resume, Job
from app.models.schemas import ResumeUploadResponse, JobMatchRequest, GeminiMatchAnalysis
from app.services.resume_parser import extract_text_from_file, parse_skills_heuristic
from app.services.gemini_matcher import gemini_matcher
from app.services.apply_agent import apply_agent

router = APIRouter(prefix="/resume", tags=["Resume & AI Matching"])


@router.post("/upload", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload resume (PDF, DOCX, TXT) and extract candidate text & skills."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_location = os.path.join(settings.UPLOAD_DIR, f"user_{current_user.id}_{file.filename}")
    
    with open(file_location, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    raw_text = extract_text_from_file(file_location)
    parsed_skills = parse_skills_heuristic(raw_text)

    resume = Resume(
        user_id=current_user.id,
        filename=file.filename,
        filepath=file_location,
        raw_text=raw_text,
        parsed_skills=parsed_skills,
        experience_summary=raw_text[:300] + "..." if raw_text else "Empty resume text"
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    return ResumeUploadResponse(
        id=resume.id,
        filename=resume.filename,
        raw_text_preview=raw_text[:200] if raw_text else "",
        parsed_skills=parsed_skills,
        experience_summary=resume.experience_summary
    )


@router.post("/match-job", response_model=GeminiMatchAnalysis)
async def match_resume_to_job(
    payload: JobMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Analyze resume fit against target job description using Google Gemini API."""
    resume_text = payload.resume_text

    if not resume_text and payload.resume_id:
        resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
        if resume:
            resume_text = resume.raw_text

    if not resume_text:
        # Fallback to latest resume uploaded by user if neither provided
        latest_resume = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.id.desc()).first()
        if latest_resume:
            resume_text = latest_resume.raw_text

    if not resume_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No resume text or uploaded resume found for evaluation. Please upload a resume or provide resume_text."
        )

    analysis = await gemini_matcher.analyze_match(
        resume_text=resume_text,
        job_description=payload.job_description,
        job_title=payload.job_title
    )
    return analysis


@router.post("/generate-application")
async def generate_application_package(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate tailored cover letter and application checklist for saved job using Gemini API."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    latest_resume = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.id.desc()).first()
    resume_text = latest_resume.raw_text if latest_resume else f"Candidate {current_user.full_name or current_user.email}"

    match_analysis = await gemini_matcher.analyze_match(
        resume_text=resume_text,
        job_description=job.description or job.title,
        job_title=job.title
    )

    user_info = {
        "email": current_user.email,
        "full_name": current_user.full_name or current_user.email.split("@")[0]
    }
    job_dict = {
        "id": job.id,
        "title": job.title,
        "company": job.company
    }

    return await apply_agent.prepare_application_package(user_info, job_dict, match_analysis)


@router.post("/apply-n8n")
async def trigger_n8n_application(
    job_id: int,
    override_webhook_url: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate Gemini AI application package & trigger n8n webhook auto-application."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    latest_resume = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.id.desc()).first()
    resume_text = latest_resume.raw_text if latest_resume else f"Candidate {current_user.full_name or current_user.email}"
    resume_path = latest_resume.filepath if latest_resume else None

    match_analysis = await gemini_matcher.analyze_match(
        resume_text=resume_text,
        job_description=job.description or job.title,
        job_title=job.title
    )

    user_info = {
        "email": current_user.email,
        "full_name": current_user.full_name or current_user.email.split("@")[0]
    }
    job_dict = {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "source_portal": job.source_portal,
        "url": job.url
    }

    return await apply_agent.trigger_n8n_auto_apply(
        user_info=user_info,
        job=job_dict,
        match_analysis=match_analysis,
        resume_filepath=resume_path,
        override_webhook_url=override_webhook_url
    )
