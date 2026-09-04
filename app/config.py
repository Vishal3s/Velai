import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Job Agent API"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Auth configuration
    SECRET_KEY: str = "super-secret-jwt-key-job-agent-2026-change-in-prod"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database
    DATABASE_URL: Optional[str] = "sqlite:///./job_agent.db"
    MONGODB_URI: Optional[str] = None
    MONGODB_DB_NAME: Optional[str] = "job_agent_db"
    
    # Gemini API for AI Resume Matching & Reasoning
    GEMINI_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    
    # Email / SMTP Settings
    SMTP_HOST: Optional[str] = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAILS_FROM_EMAIL: Optional[str] = "noreply@jobagent.com"
    
    # Storage
    UPLOAD_DIR: str = "uploads"
    STATIC_DIR: str = "static"

    # n8n Automation Settings
    N8N_WEBHOOK_URL: Optional[str] = "http://localhost:5678/webhook-test/fc70cd9e-4855-4314-84a9-43328114a702"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def get_gemini_key(self) -> Optional[str]:
        return self.GEMINI_API_KEY or self.GOOGLE_API_KEY or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")


settings = Settings()
