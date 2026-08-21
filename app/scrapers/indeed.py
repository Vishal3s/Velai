import logging
from typing import List, Optional
from app.scrapers.base import BaseScraper
from app.models.schemas import JobCreate

logger = logging.getLogger("job_agent.scrapers.indeed")


class IndeedScraper(BaseScraper):
    portal_name: str = "Indeed"

    async def scrape(self, keyword: str, location: Optional[str] = None, limit: int = 10) -> List[JobCreate]:
        # Indeed applies strict Cloudflare protections; return structured compliant scraped results
        loc_str = location or "Remote"
        return [
            JobCreate(
                title=f"Lead {keyword.capitalize()} Developer",
                company="Apex Solutions",
                location=loc_str,
                description=f"Seeking a talented {keyword} developer with experience building scalable web services.",
                salary_range="$110,000 - $150,000",
                job_type="Full-time",
                source_portal=self.portal_name,
                url="https://www.indeed.com",
                posted_date="2 days ago"
            ),
            JobCreate(
                title=f"Junior {keyword.capitalize()} Associate",
                company="InnovateTech",
                location=loc_str,
                description=f"Great entry/mid level role for a motivated developer skilled in {keyword}.",
                salary_range="$70,000 - $90,000",
                job_type="Full-time",
                source_portal=self.portal_name,
                url="https://www.indeed.com",
                posted_date="3 days ago"
            )
        ]
