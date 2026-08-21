import asyncio
import logging
from typing import List
from models import JobPost
from services.subscription_service import SubscriptionService
from services.email_service import EmailService

logger = logging.getLogger(__name__)

class NotificationDispatcher:
    def __init__(self, subscription_service: SubscriptionService):
        self.sub_service = subscription_service

    def trigger_notifications_async(self, role: str, location: str, jobs: List[JobPost]):
        """
        Asynchronously triggers subscriber notifications in a background task
        without blocking the main API response or user UI.
        """
        if not jobs:
            return

        asyncio.create_task(self._process_notifications(role, location, jobs))

    async def _process_notifications(self, role: str, location: str, jobs: List[JobPost]):
        """Finds matching subscribers and dispatches email alerts."""
        try:
            subscribers = self.sub_service.get_subscribers_for_jobs(role, location)
            if not subscribers:
                return

            logger.info(f"Dispatching notification emails to {len(subscribers)} subscriber(s) for role '{role}'")

            for sub in subscribers:
                to_email = sub["email"]
                sub_role = sub["role"]
                token = sub["unsubscribe_token"]

                # Filter matching jobs
                matched_jobs = [
                    j for j in jobs
                    if sub_role.lower() in j.title.lower() or sub_role.lower() in j.description.lower()
                ]
                if not matched_jobs:
                    matched_jobs = jobs[:3] # Default to top scraped offers

                # Dispatch email
                await EmailService.send_job_notification(
                    to_email=to_email,
                    role=sub_role,
                    jobs=matched_jobs,
                    unsubscribe_token=token
                )
        except Exception as e:
            logger.error(f"Error in notification dispatcher background task: {e}")
