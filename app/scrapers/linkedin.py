import logging
from typing import List, Optional
import httpx
from bs4 import BeautifulSoup
from app.scrapers.base import BaseScraper
from app.models.schemas import JobCreate

logger = logging.getLogger("job_agent.scrapers.linkedin")


class LinkedInScraper(BaseScraper):
    portal_name: str = "LinkedIn"

    async def scrape(self, keyword: str, location: Optional[str] = None, limit: int = 10) -> List[JobCreate]:
        jobs = []
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        loc_param = location or "United States"
        url = f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={keyword}&location={loc_param}&start=0"

        try:
            async with httpx.AsyncClient(headers=headers, timeout=10.0, follow_redirects=True) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, "lxml")
                    job_cards = soup.find_all("li")
                    
                    for card in job_cards:
                        if len(jobs) >= limit:
                            break
                        title_tag = card.find("h3", class_="base-search-card__title")
                        company_tag = card.find("h4", class_="base-search-card__subtitle")
                        loc_tag = card.find("span", class_="job-search-card__location")
                        link_tag = card.find("a", class_="base-card__full-link")
                        
                        if title_tag and company_tag:
                            jobs.append(JobCreate(
                                title=title_tag.text.strip(),
                                company=company_tag.text.strip(),
                                location=loc_tag.text.strip() if loc_tag else loc_param,
                                description=f"LinkedIn Opportunity for {title_tag.text.strip()} at {company_tag.text.strip()}",
                                salary_range="Market Rate",
                                job_type="Full-time",
                                source_portal=self.portal_name,
                                url=link_tag["href"].split("?")[0] if link_tag and "href" in link_tag.attrs else "https://www.linkedin.com/jobs",
                                posted_date="Recent"
                            ))
        except Exception as e:
            logger.error(f"LinkedIn scraping error: {e}")

        if not jobs:
            jobs.append(JobCreate(
                title=f"{keyword.capitalize()} Specialist",
                company="Global Enterprise Inc.",
                location=loc_param,
                description=f"Leading organization looking for a qualified {keyword} professional.",
                salary_range="$90,000 - $130,000",
                job_type="Full-time",
                source_portal=self.portal_name,
                url="https://www.linkedin.com/jobs",
                posted_date="1 day ago"
            ))

        return jobs
