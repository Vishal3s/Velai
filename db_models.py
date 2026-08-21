from datetime import datetime, timezone
import uuid
from typing import Optional, Any, Dict

class User:
    def __init__(
        self,
        email: str,
        hashed_password: str,
        full_name: Optional[str] = None,
        is_active: bool = True,
        id: Optional[Any] = None,
        created_at: Optional[datetime] = None
    ):
        self.id = str(id) if id is not None else str(uuid.uuid4())
        self.email = email
        self.full_name = full_name
        self.hashed_password = hashed_password
        self.is_active = is_active
        self.created_at = created_at or datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "hashed_password": self.hashed_password,
            "is_active": self.is_active,
            "created_at": self.created_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        if not data:
            return None
        return cls(
            id=data.get("id") or str(data.get("_id", "")),
            email=data.get("email"),
            full_name=data.get("full_name"),
            hashed_password=data.get("hashed_password"),
            is_active=data.get("is_active", True),
            created_at=data.get("created_at")
        )

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', full_name='{self.full_name}')>"

class SavedJob:
    def __init__(
        self,
        job_id: str,
        title: str,
        company: str,
        job_url: str,
        user_id: Optional[Any] = None,
        location: Optional[str] = None,
        salary: Optional[str] = None,
        source: Optional[str] = None,
        saved_at: Optional[datetime] = None,
        id: Optional[Any] = None
    ):
        self.id = str(id) if id is not None else str(uuid.uuid4())
        self.user_id = str(user_id) if user_id is not None else None
        self.job_id = job_id
        self.title = title
        self.company = company
        self.location = location
        self.salary = salary
        self.job_url = job_url
        self.source = source
        self.saved_at = saved_at or datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "salary": self.salary,
            "job_url": self.job_url,
            "source": self.source,
            "saved_at": self.saved_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        if not data:
            return None
        return cls(
            id=data.get("id") or str(data.get("_id", "")),
            user_id=data.get("user_id"),
            job_id=data.get("job_id"),
            title=data.get("title"),
            company=data.get("company"),
            location=data.get("location"),
            salary=data.get("salary"),
            job_url=data.get("job_url"),
            source=data.get("source"),
            saved_at=data.get("saved_at")
        )

class ApplicationTracker:
    def __init__(
        self,
        job_id: str,
        title: str,
        company: str,
        job_url: str,
        user_id: Optional[Any] = None,
        location: Optional[str] = None,
        source: Optional[str] = None,
        status: str = "Applied",
        notes: Optional[str] = None,
        applied_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        id: Optional[Any] = None
    ):
        self.id = str(id) if id is not None else str(uuid.uuid4())
        self.user_id = str(user_id) if user_id is not None else None
        self.job_id = job_id
        self.title = title
        self.company = company
        self.location = location
        self.job_url = job_url
        self.source = source
        self.status = status
        self.notes = notes
        self.applied_at = applied_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "job_url": self.job_url,
            "source": self.source,
            "status": self.status,
            "notes": self.notes,
            "applied_at": self.applied_at,
            "updated_at": self.updated_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        if not data:
            return None
        return cls(
            id=data.get("id") or str(data.get("_id", "")),
            user_id=data.get("user_id"),
            job_id=data.get("job_id"),
            title=data.get("title"),
            company=data.get("company"),
            location=data.get("location"),
            job_url=data.get("job_url"),
            source=data.get("source"),
            status=data.get("status", "Applied"),
            notes=data.get("notes"),
            applied_at=data.get("applied_at"),
            updated_at=data.get("updated_at")
        )

class CachedJobPost:
    def __init__(
        self,
        id: str,
        title: str,
        company: str,
        job_url: str,
        source: str,
        location: Optional[str] = None,
        salary: Optional[str] = None,
        experience_required: Optional[str] = None,
        skills: Optional[str] = None,
        description: Optional[str] = None,
        posted_date: Optional[str] = None,
        created_at: Optional[datetime] = None
    ):
        self.id = str(id)
        self.title = title
        self.company = company
        self.location = location
        self.salary = salary
        self.experience_required = experience_required
        self.skills = skills
        self.description = description
        self.job_url = job_url
        self.source = source
        self.posted_date = posted_date
        self.created_at = created_at or datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "salary": self.salary,
            "experience_required": self.experience_required,
            "skills": self.skills,
            "description": self.description,
            "job_url": self.job_url,
            "source": self.source,
            "posted_date": self.posted_date,
            "created_at": self.created_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        if not data:
            return None
        return cls(
            id=data.get("id"),
            title=data.get("title"),
            company=data.get("company"),
            location=data.get("location"),
            salary=data.get("salary"),
            experience_required=data.get("experience_required"),
            skills=data.get("skills"),
            description=data.get("description"),
            job_url=data.get("job_url"),
            source=data.get("source"),
            posted_date=data.get("posted_date"),
            created_at=data.get("created_at")
        )