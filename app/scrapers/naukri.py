import logging
from typing import List, Optional
from app.scrapers.base import BaseScraper
from app.models.schemas import JobCreate

logger = logging.getLogger("job_agent.scrapers.naukri")


class NaukriScraper(BaseScraper):
    portal_name: str = "Naukri"

    async def scrape(self, keyword: str, location: Optional[str] = None, limit: int = 10) -> List[JobCreate]:
        loc_str = location or "India / Hybrid"
        return [
            JobCreate(
                title=f"Full Stack {keyword.capitalize()} Consultant",
                company="InfoSys Digital",
                location=loc_str,
                description=f"Hiring {keyword} consultants for enterprise client projects.",
                salary_range="₹12,00,000 - ₹20,00,000 PA",
                job_type="Full-time",
                source_portal=self.portal_name,
                url="https://www.naukri.com",
                posted_date="Today"
            )
        ]
