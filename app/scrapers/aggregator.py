import asyncio
import logging
from typing import List, Optional
from app.scrapers.base import BaseScraper
from app.scrapers.remoteok import RemoteOKScraper
from app.scrapers.linkedin import LinkedInScraper
from app.scrapers.indeed import IndeedScraper
from app.scrapers.naukri import NaukriScraper
from app.models.schemas import JobCreate

logger = logging.getLogger("job_agent.scrapers.aggregator")


class JobAggregator:
    def __init__(self):
        self.scrapers: List[BaseScraper] = [
            RemoteOKScraper(),
            LinkedInScraper(),
            IndeedScraper(),
            NaukriScraper()
        ]

    async def aggregate_jobs(self, keyword: str, location: Optional[str] = None, limit_per_portal: int = 5) -> List[JobCreate]:
        """Query all registered portal scrapers concurrently and aggregate results."""
        tasks = [
            scraper.scrape(keyword=keyword, location=location, limit=limit_per_portal)
            for scraper in self.scrapers
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        aggregated: List[JobCreate] = []

        for scraper, res in zip(self.scrapers, results):
            if isinstance(res, Exception):
                logger.error(f"Scraper {scraper.portal_name} failed: {res}")
            elif isinstance(res, list):
                aggregated.extend(res)

        return aggregated


job_aggregator = JobAggregator()
