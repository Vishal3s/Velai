import asyncio
import logging
from typing import List
from models import JobPost, SearchQuery
from scrapers.remotive import RemotiveScraper
from scrapers.linkedin import LinkedInScraper
from scrapers.remoteok import RemoteOKScraper
from scrapers.arbeitnow import ArbeitnowScraper

logger = logging.getLogger(__name__)

class JobAggregator:
    def __init__(self):
        self.scrapers = [
            RemotiveScraper(),     # Replaces Naukri (406) — free remote jobs API
            LinkedInScraper(),     # Working ✅
            RemoteOKScraper(),     # Working ✅
            ArbeitnowScraper(),    # Replaces Indeed (403) — free international jobs API
        ]

    async def search_all(self, query: SearchQuery) -> List[JobPost]:
        """Runs all job scrapers (Remotive, LinkedIn, RemoteOK, Arbeitnow) concurrently and merges results."""
        tasks = [scraper.search_jobs(query) for scraper in self.scrapers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_jobs: List[JobPost] = []
        seen_keys = set()

        for res in results:
            if isinstance(res, list):
                for job in res:
                    # Deduplicate by company + title snippet safely
                    comp_clean = (job.company or "Unknown").lower().strip()
                    title_clean = (job.title or "Untitled").lower().strip()[:20]
                    dedup_key = f"{comp_clean}_{title_clean}"
                    if dedup_key not in seen_keys:
                        seen_keys.add(dedup_key)
                        all_jobs.append(job)
            elif isinstance(res, Exception):
                logger.error(f"Scraper error: {res}")

        logger.info(f"JobAggregator: total {len(all_jobs)} unique jobs aggregated.")
        return all_jobs
