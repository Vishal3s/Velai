from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, ConfigDict


# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    email: Optional[str] = None


# Job Schemas
class JobBase(BaseModel):
    title: str
    company: str
    location: Optional[str] = None
    description: Optional[str] = None
    salary_range: Optional[str] = None
    job_type: Optional[str] = None
    source_portal: str
    url: Optional[str] = None
    posted_date: Optional[str] = None


class JobCreate(JobBase):
    pass


class JobResponse(JobBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Resume & Gemini Matcher Schemas
class ResumeUploadResponse(BaseModel):
    id: int
    filename: str
    raw_text_preview: str
    parsed_skills: List[str] = []
    experience_summary: Optional[str] = None


class JobMatchRequest(BaseModel):
    resume_id: Optional[int] = None
    resume_text: Optional[str] = None
    job_description: str
    job_title: Optional[str] = None


class GeminiMatchAnalysis(BaseModel):
    match_score: float  # Percentage 0 - 100
    fit_level: str      # Excellent, Good, Moderate, Poor
    key_matching_skills: List[str]
    missing_critical_skills: List[str]
    strengths: List[str]
    improvement_areas: List[str]
    tailored_summary: str
    recommended_cover_letter_opening: str


# Subscription Schemas
class SubscriptionBase(BaseModel):
    keywords: str
    location: Optional[str] = None
    frequency: str = "daily"


class SubscriptionCreate(SubscriptionBase):
    pass


class SubscriptionResponse(SubscriptionBase):
    id: int
    user_id: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
