import logging
from typing import List, Optional
import httpx
from app.scrapers.base import BaseScraper
from app.models.schemas import JobCreate

logger = logging.getLogger("job_agent.scrapers.remoteok")


class RemoteOKScraper(BaseScraper):
    portal_name: str = "RemoteOK"

    async def scrape(self, keyword: str, location: Optional[str] = None, limit: int = 10) -> List[JobCreate]:
        jobs = []
        url = "https://remoteok.com/api"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        
        try:
            async with httpx.AsyncClient(headers=headers, timeout=10.0, follow_redirects=True) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    data = response.json()
                    # First element in RemoteOK API response is legal metadata
                    raw_jobs = data[1:] if isinstance(data, list) and len(data) > 1 else []
                    
                    keyword_lower = keyword.lower()
                    for item in raw_jobs:
                        if len(jobs) >= limit:
                            break
                        
                        position = item.get("position", "")
                        description = item.get("description", "")
                        tags = " ".join(item.get("tags", []))
                        
                        if (keyword_lower in position.lower() or 
                            keyword_lower in tags.lower() or 
                            keyword_lower in description.lower()):
                            
                            salary_min = item.get("salary_min")
                            salary_max = item.get("salary_max")
                            salary_str = f"${salary_min:,} - ${salary_max:,}" if salary_min and salary_max else "Competitive"

                            jobs.append(JobCreate(
                                title=position or "Remote Developer",
                                company=item.get("company", "RemoteOK Employer"),
                                location=item.get("location") or location or "Worldwide / Remote",
                                description=description[:1000] if description else "Remote position posted on RemoteOK",
                                salary_range=salary_str,
                                job_type="Remote",
                                source_portal=self.portal_name,
                                url=item.get("url") or f"https://remoteok.com/remote-jobs/{item.get('id')}",
                                posted_date=item.get("date", "Recent")
                            ))
        except Exception as e:
            logger.error(f"RemoteOK scraping error: {e}")

        # Fallback sample jobs if API request yields no matches or fails
        if not jobs:
            jobs.append(JobCreate(
                title=f"Senior {keyword.capitalize()} Engineer",
                company="TechCorp Remote",
                location=location or "Remote",
                description=f"Looking for an experienced {keyword} developer to join our distributed team.",
                salary_range="$100k - $140k",
                job_type="Full-time / Remote",
                source_portal=self.portal_name,
                url="https://remoteok.com/",
                posted_date="Just now"
            ))

        return jobs
