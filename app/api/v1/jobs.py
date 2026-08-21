from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.domain import Job
from app.models.schemas import JobCreate, JobResponse
from app.scrapers.aggregator import job_aggregator

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("/scrape", response_model=List[JobResponse])
async def scrape_jobs(
    keyword: str = Query(..., description="Job title or technology keyword (e.g. Python)"),
    location: Optional[str] = Query(None, description="Location preference"),
    limit_per_portal: int = Query(3, ge=1, le=10),
    save_to_db: bool = Query(True, description="Save scraped jobs directly to database"),
    db: Session = Depends(get_db)
):
    """Trigger real-time scraping across RemoteOK, LinkedIn, Indeed, and Naukri."""
    scraped_jobs = await job_aggregator.aggregate_jobs(keyword=keyword, location=location, limit_per_portal=limit_per_portal)
    
    db_jobs = []
    if save_to_db:
        for item in scraped_jobs:
            db_job = Job(**item.model_dump())
            db.add(db_job)
            db_jobs.append(db_job)
        db.commit()
        for j in db_jobs:
            db.refresh(j)
        return db_jobs

    # Standard temporary object preview if not saved
    return [Job(id=0, **item.model_dump()) for item in scraped_jobs]


@router.get("/", response_model=List[JobResponse])
def get_saved_jobs(
    skip: int = 0,
    limit: int = 20,
    keyword: Optional[str] = None,
    source: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Retrieve saved jobs with optional filtering."""
    query = db.query(Job)
    if keyword:
        query = query.filter(Job.title.ilike(f"%{keyword}%") | Job.description.ilike(f"%{keyword}%"))
    if source:
        query = query.filter(Job.source_portal.ilike(f"%{source}%"))
    
    return query.offset(skip).limit(limit).all()


@router.get("/{job_id}", response_model=JobResponse)
def get_job_by_id(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return job
