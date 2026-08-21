import uvicorn
from fastapi import FastAPI, HTTPException, Query, UploadFile, File, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, EmailStr
import os
import logging
import asyncio
from typing import List, Optional, Dict, Any

from models import SearchQuery, SearchResponse, ApplyRequest, JobPost
from scrapers.aggregator import JobAggregator
from services.location_categorizer import LocationCategorizer
from services.apply_agent import ApplyAgent
from services.subscription_service import SubscriptionService
from services.notification_dispatcher import NotificationDispatcher
from services.email_service import EmailService
from services.config_manager import ConfigManager
from services.resume_parser import ResumeParser
from services.vector_database import VectorDatabase
from services.rag_recommender import RAGRecommender

from database import get_db, init_mongo_indexes
import db_models
from auth_routes import router as auth_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("JobAgentApp")

# Initialize MongoDB database indexes
try:
    init_mongo_indexes()
    logger.info("MongoDB database collections and indexes initialized successfully.")
except Exception as e:
    logger.warning(f"Could not initialize MongoDB indexes on startup: {e}")

app = FastAPI(
    title="Velai (வேலை) - AI Job & Talent Match Platform",
    description="Full-fledged Semantic RAG Pipeline with Infinite Scrolling, Auto-Populated Job Feed & Auto-Refresh",
    version="3.5.0"
)

app.include_router(auth_router)

# Core Services
aggregator = JobAggregator()
apply_agent = ApplyAgent()
subscription_service = SubscriptionService()
notification_dispatcher = NotificationDispatcher(subscription_service)
config_manager = ConfigManager()

# Production RAG Vector Store & Recommender Pipeline
vector_database = VectorDatabase()
rag_recommender = RAGRecommender(vector_database)

current_candidate_profile: Optional[Dict[str, Any]] = None
all_cached_jobs: List[JobPost] = []

os.makedirs("static", exist_ok=True)
os.makedirs("uploads", exist_ok=True)

class SubscribeRequest(BaseModel):
    email: str
    role: str
    location: Optional[str] = ""

class ConfigRequest(BaseModel):
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str
    smtp_password: str
    from_email: Optional[str] = ""

POPULAR_JOB_ROLES = [
    "Full Stack Developer", "Frontend Developer", "Backend Developer", "Python Developer",
    "Data Scientist", "Machine Learning Engineer", "AI Engineer", "DevOps Engineer",
    "Cloud Architect", "Software Engineer", "React Developer", "Java Developer",
    "Node.js Developer", "Product Manager", "UI/UX Designer", "Data Analyst",
    "Cybersecurity Analyst", "QA Automation Engineer", "iOS Developer", "Android Developer",
    "Mobile App Developer", "Database Administrator", "Site Reliability Engineer (SRE)",
    "Solutions Architect", "Business Analyst", "Scrum Master", "Systems Administrator"
]

POPULAR_LOCATIONS = [
    "Chennai", "Bengaluru", "Hyderabad", "Mumbai", "Pune", "Delhi NCR",
    "Remote", "New York", "London", "San Francisco", "Austin", "Singapore",
    "Toronto", "Sydney", "Berlin", "Dubai", "Chicago", "Seattle"
]

_startup_ready: bool = False

async def _init_default_jobs():
    global all_cached_jobs, _startup_ready
    try:
        query = SearchQuery(role="Software Developer", location="")
        jobs = await aggregator.search_all(query)
        all_cached_jobs = jobs
        vector_database.index_jobs(jobs)
        logger.info(f"Startup job feed ready: {len(jobs)} jobs loaded.")
    except Exception as e:
        logger.warning(f"Startup job fetch notice: {e}")
    finally:
        _startup_ready = True

@app.on_event("startup")
async def startup_event():
    """Initializes default job listings on server startup for instant landing page population."""
    logger.info("Initializing landing page default job feed...")
    asyncio.create_task(_init_default_jobs())

@app.get("/api/status")
async def get_status():
    """
    Returns server readiness status. The frontend polls this on initial load
    to know when the startup job cache has been populated.
    """
    return {
        "ready": _startup_ready,
        "cached_jobs": len(all_cached_jobs)
    }

@app.get("/api/jobs/recent")
async def get_recent_jobs(
    page: int = Query(1, ge=1, description="Page number for infinite scroll"),
    limit: int = Query(10, ge=1, le=50, description="Items per page")
):
    """
    Returns latest job listings with pagination support for infinite scrolling.
    If the startup cache is not yet ready, waits up to 15s for it to populate.
    """
    global all_cached_jobs
    # If cache is still being populated by the startup task, wait briefly
    if not all_cached_jobs:
        for _ in range(15):
            await asyncio.sleep(1)
            if all_cached_jobs:
                break

    # Fallback: if still empty after waiting, trigger a fresh fetch
    if not all_cached_jobs:
        query = SearchQuery(role="Software Engineer", location="")
        all_cached_jobs = await aggregator.search_all(query)
        vector_database.index_jobs(all_cached_jobs)

    location_groups = LocationCategorizer.categorize_jobs(all_cached_jobs)
    sources = list(set([j.source for j in all_cached_jobs]))

    total_jobs = len(all_cached_jobs)
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    paginated_jobs = all_cached_jobs[start_idx:end_idx]
    has_more = end_idx < total_jobs

    return {
        "total_jobs": total_jobs,
        "page": page,
        "limit": limit,
        "has_more": has_more,
        "sources_searched": sources,
        "location_groups": location_groups,
        "jobs": paginated_jobs
    }


@app.get("/api/config")
async def get_email_config():
    """Returns current SMTP email configuration."""
    cfg = config_manager.load_config()
    return {
        "smtp_server": cfg.get("smtp_server", "smtp.gmail.com"),
        "smtp_port": cfg.get("smtp_port", 587),
        "smtp_username": cfg.get("smtp_username", ""),
        "from_email": cfg.get("from_email", ""),
        "configured": bool(cfg.get("smtp_username") and cfg.get("smtp_password"))
    }

@app.post("/api/config")
async def update_email_config(req: ConfigRequest):
    """Updates SMTP email server configuration."""
    if not req.smtp_username.strip() or not req.smtp_password.strip():
        raise HTTPException(status_code=400, detail="Email address and App Password are required.")

    new_cfg = {
        "smtp_server": req.smtp_server.strip(),
        "smtp_port": req.smtp_port,
        "smtp_username": req.smtp_username.strip(),
        "smtp_password": req.smtp_password.strip(),
        "from_email": req.from_email.strip() or req.smtp_username.strip()
    }
    config_manager.save_config(new_cfg)
    return {"status": "success", "message": "Email SMTP settings saved successfully!"}

@app.get("/api/suggestions")
async def get_role_suggestions(q: str = Query("", description="Query string for job role suggestions")):
    """Returns dynamic autocomplete suggestions for job roles as the user types."""
    query_clean = q.strip().lower()
    if not query_clean:
        return {"suggestions": POPULAR_JOB_ROLES[:8]}

    matched = [role for role in POPULAR_JOB_ROLES if query_clean in role.lower()]
    return {"suggestions": matched[:8]}

@app.get("/api/suggestions/location")
async def get_location_suggestions(q: str = Query("", description="Query string for location suggestions")):
    """Returns dynamic autocomplete suggestions for target locations (e.g. Chennai, Bengaluru, Remote)."""
    query_clean = q.strip().lower()
    if not query_clean:
        return {"suggestions": POPULAR_LOCATIONS[:8]}

    matched = [loc for loc in POPULAR_LOCATIONS if query_clean in loc.lower()]
    return {"suggestions": matched[:8]}

@app.post("/api/resume/upload")
async def upload_resume_and_match(file: UploadFile = File(...)):
    """
    RAG Upload Endpoint:
    Parses resume, runs semantic vector retrieval, LLM reasoning, and returns AI personalized matches.
    """
    global current_candidate_profile, all_cached_jobs
    if not file.filename.lower().endswith(('.pdf', '.docx', '.doc', '.txt')):
        raise HTTPException(status_code=400, detail="Only PDF, DOCX, and TXT resume files are supported.")

    file_bytes = await file.read()
    profile = ResumeParser.parse_resume(file_bytes, file.filename)
    current_candidate_profile = profile

    if not vector_database.metadata_store:
        default_query = SearchQuery(role=profile["target_role"], location="")
        jobs = await aggregator.search_all(default_query)
        all_cached_jobs = jobs
        vector_database.index_jobs(jobs)

    recommendations = rag_recommender.recommend_jobs_for_resume(profile, top_k=20)

    return {
        "status": "success",
        "candidate_profile": {
            "target_role": profile["target_role"],
            "skills": profile["skills"],
            "experience_years": profile["experience_years"],
            "education": profile["education"],
            "certifications": profile["certifications"],
            "summary": profile["summary"],
            "filename": profile["filename"]
        },
        "total_recommendations": len(recommendations),
        "recommendations": recommendations
    }

@app.post("/api/search", response_model=SearchResponse)
async def search_jobs(query: SearchQuery):
    """Scrapes & aggregates job postings dynamically for the location/role, caches to DB & vector store."""
    global all_cached_jobs
    if not query.role.strip():
        raise HTTPException(status_code=400, detail="Job role is required")

    logger.info(f"Triggering smart location scraper for Role='{query.role}', Location='{query.location}'")
    
    # Run smart aggregator scrapers for the specific location and role
    jobs = await aggregator.search_all(query)
    all_cached_jobs = jobs

    # Cache newly retrieved jobs in MongoDB database
    try:
        db = database.get_db()
        if db is not None:
            for j in jobs:
                cached_entry = db_models.CachedJobPost(
                    id=j.id,
                    title=j.title,
                    company=j.company,
                    location=j.location,
                    salary=j.salary,
                    experience_required=j.experience_required,
                    skills=",".join(j.skills) if j.skills else "",
                    description=j.description,
                    job_url=j.job_url,
                    source=j.source,
                    posted_date=j.posted_date
                )
                db.cached_jobs.update_one(
                    {"id": j.id},
                    {"$set": cached_entry.to_dict()},
                    upsert=True
                )
    except Exception as db_err:
        logger.warning(f"Database job caching notice: {db_err}")

    # Re-index in FAISS vector database
    vector_database.index_jobs(jobs)

    location_groups = LocationCategorizer.categorize_jobs(jobs)
    sources = list(set([j.source for j in jobs]))

    notification_dispatcher.trigger_notifications_async(query.role, query.location, jobs)

    return SearchResponse(
        query=query,
        total_jobs=len(jobs),
        location_groups=location_groups,
        jobs=jobs,
        sources_searched=sources
    )

@app.post("/api/subscribe")
async def subscribe_notifications(req: SubscribeRequest):
    """Subscribes user email for job notifications."""
    success, message, sub_data = subscription_service.subscribe(
        email=req.email,
        role=req.role,
        location=req.location
    )
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return {"status": "success", "message": message, "subscription": sub_data}

@app.get("/api/unsubscribe")
async def unsubscribe_notifications(token: str = Query(..., description="Unsubscribe token")):
    """Deactivates email subscription for a user token."""
    success, message = subscription_service.unsubscribe(token)
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return {"status": "success", "message": message}

@app.post("/api/test-email")
async def send_test_email(email: str = Query(..., description="Email address to send test job notification")):
    """Diagnostic endpoint to send a test job alert email to verify delivery."""
    if not SubscriptionService.validate_email(email):
        raise HTTPException(status_code=400, detail="Invalid email format")

    sample_jobs = [
        JobPost(
            id="test-1",
            title="Senior AI & Python Engineer",
            company="Innovate AI Tech",
            location="Bengaluru, India",
            description="Diagnostic test email for JobAgent notification system.",
            salary="₹20 - ₹30 LPA",
            experience_required="3+ Yrs",
            job_url="https://www.naukri.com",
            source="Naukri",
            skills=["Python", "FastAPI", "AI Agents"],
            posted_date="Just Now"
        )
    ]

    success, status_msg = await EmailService.send_job_notification(
        to_email=email,
        role="AI & Python Engineer",
        jobs=sample_jobs,
        unsubscribe_token="demo-unsubscribe-token"
    )

    if not success:
        raise HTTPException(status_code=400, detail=status_msg)

    return {"status": "success", "recipient": email, "message": status_msg}

@app.post("/api/apply")
async def apply_to_job(request: ApplyRequest):
    """Triggers automated application submission for a specific job offer using the Agent."""
    logger.info(f"Received apply request for Job ID {request.job_id} ({request.source})")
    result = await apply_agent.apply_to_job(request)
    return result

@app.get("/api/apply/status/{app_id}")
async def check_apply_status(app_id: str):
    """Retrieves real-time status and logs for an application process."""
    return apply_agent.get_status(app_id)

from datetime import datetime, timezone

class SaveJobRequest(BaseModel):
    job_id: str
    title: str
    company: str
    location: Optional[str] = ""
    salary: Optional[str] = ""
    job_url: str
    source: Optional[str] = ""

class ApplicationTrackRequest(BaseModel):
    job_id: str
    title: str
    company: str
    location: Optional[str] = ""
    job_url: str
    source: Optional[str] = ""
    status: Optional[str] = "Applied"
    notes: Optional[str] = ""

class ApplicationStatusUpdateRequest(BaseModel):
    application_id: str
    status: str
    notes: Optional[str] = None

from services.auth_service import get_current_user

# Helper to get current user optionally without throwing 401 error for guest users
def get_optional_current_user(request: Request, db = Depends(get_db)) -> Optional[db_models.User]:
    try:
        return get_current_user(request=request, db=db)
    except HTTPException:
        return None

@app.post("/api/jobs/save")
async def save_job(
    req: SaveJobRequest,
    db = Depends(get_db),
    current_user: Optional[db_models.User] = Depends(get_optional_current_user)
):
    """Saves a job bound to the authenticated user profile in MongoDB."""
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection error.")

    user_id = current_user.id if current_user else None
    
    existing = db.saved_jobs.find_one({
        "job_id": req.job_id,
        "user_id": user_id
    })
    if existing:
        return {"status": "success", "message": "Job is already saved."}

    new_saved = db_models.SavedJob(
        user_id=user_id,
        job_id=req.job_id,
        title=req.title,
        company=req.company,
        location=req.location,
        salary=req.salary,
        job_url=req.job_url,
        source=req.source
    )
    db.saved_jobs.insert_one(new_saved.to_dict())
    return {"status": "success", "message": "Job saved successfully!"}

@app.get("/api/jobs/saved")
async def get_saved_jobs(
    db = Depends(get_db),
    current_user: Optional[db_models.User] = Depends(get_optional_current_user)
):
    """Fetches saved jobs for the currently logged-in user profile from MongoDB."""
    if not current_user or db is None:
        return {"status": "success", "saved_jobs": []}

    cursor = db.saved_jobs.find({"user_id": current_user.id}).sort("saved_at", -1)
    saved_list = []
    for doc in cursor:
        job_obj = db_models.SavedJob.from_dict(doc)
        saved_list.append({
            "id": job_obj.id,
            "job_id": job_obj.job_id,
            "title": job_obj.title,
            "company": job_obj.company,
            "location": job_obj.location,
            "salary": job_obj.salary,
            "job_url": job_obj.job_url,
            "source": job_obj.source,
            "saved_at": job_obj.saved_at.isoformat() if hasattr(job_obj.saved_at, "isoformat") else str(job_obj.saved_at)
        })

    return {"status": "success", "saved_jobs": saved_list}

@app.delete("/api/jobs/saved/{job_identifier}")
async def delete_saved_job(
    job_identifier: str,
    db = Depends(get_db),
    current_user: Optional[db_models.User] = Depends(get_optional_current_user)
):
    """Removes a job from saved list for the authenticated user profile in MongoDB."""
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection error.")

    user_id = current_user.id if current_user else None
    
    res = db.saved_jobs.delete_one({
        "user_id": user_id,
        "$or": [{"id": job_identifier}, {"job_id": job_identifier}]
    })

    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Saved job not found.")
    return {"status": "success", "message": "Saved job removed."}

@app.post("/api/applications/track")
async def track_application(
    req: ApplicationTrackRequest,
    db = Depends(get_db),
    current_user: Optional[db_models.User] = Depends(get_optional_current_user)
):
    """Tracks a new job application bound to the logged-in user profile in MongoDB."""
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection error.")

    user_id = current_user.id if current_user else None

    existing = db.applications.find_one({
        "job_id": req.job_id,
        "user_id": user_id
    })

    now = datetime.now(timezone.utc)
    if existing:
        update_fields = {"status": req.status, "updated_at": now}
        if req.notes:
            update_fields["notes"] = req.notes
        db.applications.update_one({"_id": existing["_id"]}, {"$set": update_fields})
        status_msg = req.status
    else:
        app_entry = db_models.ApplicationTracker(
            user_id=user_id,
            job_id=req.job_id,
            title=req.title,
            company=req.company,
            location=req.location,
            job_url=req.job_url,
            source=req.source,
            status=req.status,
            notes=req.notes
        )
        db.applications.insert_one(app_entry.to_dict())
        status_msg = app_entry.status
    
    return {"status": "success", "message": f"Application tracked as '{status_msg}'."}

@app.get("/api/applications/history")
async def get_application_history(
    db = Depends(get_db),
    current_user: Optional[db_models.User] = Depends(get_optional_current_user)
):
    """Retrieves candidate application history & tracking stages from MongoDB."""
    if not current_user or db is None:
        return {"status": "success", "applications": []}

    cursor = db.applications.find({"user_id": current_user.id}).sort("updated_at", -1)
    app_list = []
    for doc in cursor:
        a = db_models.ApplicationTracker.from_dict(doc)
        app_list.append({
            "id": a.id,
            "job_id": a.job_id,
            "title": a.title,
            "company": a.company,
            "location": a.location,
            "job_url": a.job_url,
            "source": a.source,
            "status": a.status,
            "notes": a.notes,
            "applied_at": a.applied_at.isoformat() if hasattr(a.applied_at, "isoformat") else str(a.applied_at),
            "updated_at": a.updated_at.isoformat() if hasattr(a.updated_at, "isoformat") else str(a.updated_at)
        })

    return {"status": "success", "applications": app_list}

@app.put("/api/applications/status")
async def update_application_status(req: ApplicationStatusUpdateRequest, db = Depends(get_db)):
    """Updates status or notes of an existing application in MongoDB."""
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection error.")

    existing = db.applications.find_one({"$or": [{"id": req.application_id}, {"_id": req.application_id}]})
    if not existing:
        raise HTTPException(status_code=404, detail="Application record not found.")

    update_fields = {"status": req.status, "updated_at": datetime.now(timezone.utc)}
    if req.notes is not None:
        update_fields["notes"] = req.notes

    db.applications.update_one({"_id": existing["_id"]}, {"$set": update_fields})
    return {"status": "success", "message": "Application status updated successfully!"}


app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_index():
    index_path = os.path.join("static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path, headers={"Cache-Control": "no-cache, no-store, must-revalidate"})
    return {"message": "AI Job Agent API Running. Access UI at /static/index.html"}

@app.get("/login")
async def read_login():
    login_path = os.path.join("static", "login.html")
    if os.path.exists(login_path):
        return FileResponse(login_path)
    return {"message": "Login page not found."}

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
