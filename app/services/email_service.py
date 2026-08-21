import logging
from typing import List
from app.config import settings

logger = logging.getLogger("job_agent.email")


class EmailService:
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD

    def send_job_alert(self, to_email: str, keywords: str, jobs: List[dict]) -> bool:
        """Send job notification alert to subscriber."""
        if not self.smtp_user or not self.smtp_password:
            logger.info(f"[Email Service Simulated] Would send {len(jobs)} job matches for '{keywords}' to {to_email}")
            return True

        # In production setup, send real MIME email via smtplib
        try:
            logger.info(f"Sending email notification to {to_email} with {len(jobs)} jobs")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")
            return False


email_service = EmailService()
