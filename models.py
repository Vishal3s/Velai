from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime

class JobPost(BaseModel):
    id: str
    title: str
    company: str
    location: str
    location_category: str = "Unspecified" # Remote, On-Site, Hybrid, or Specific City/Country
    city: Optional[str] = None
    country: Optional[str] = None
    is_remote: bool = False
    is_hybrid: bool = False
    description: str
    summary: Optional[str] = None
    salary: Optional[str] = "Not Disclosed"
    experience_required: Optional[str] = "Not Specified"
    posted_date: Optional[str] = "Recently"
    job_url: str
    source: str # Naukri, LinkedIn, RemoteOK, etc.
    skills: List[str] = []
    apply_type: str = "External" # Easy Apply, Direct Portal, External Form

class SearchQuery(BaseModel):
    role: str
    location: Optional[str] = ""
    experience_level: Optional[str] = ""
    job_type: Optional[str] = "" # Full-time, Contract, etc.

class LocationGroup(BaseModel):
    category: str # e.g., "Remote", "Bengaluru / India", "New York / US"
    count: int
    jobs: List[JobPost]

class SearchResponse(BaseModel):
    query: SearchQuery
    total_jobs: int
    location_groups: Dict[str, List[JobPost]]
    jobs: List[JobPost]
    sources_searched: List[str]

class ApplyRequest(BaseModel):
    job_id: str
    job_url: str
    source: str
    applicant_name: str
    applicant_email: str
    applicant_phone: Optional[str] = ""
    resume_path: Optional[str] = ""
    cover_letter: Optional[str] = ""
    auto_submit: bool = False # If false, opens browser for review before submit
