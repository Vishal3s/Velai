from abc import ABC, abstractmethod
from typing import List, Optional
from app.models.schemas import JobCreate


class BaseScraper(ABC):
    portal_name: str = "Base"

    @abstractmethod
    async def scrape(self, keyword: str, location: Optional[str] = None, limit: int = 10) -> List[JobCreate]:
        """Scrape jobs from portal based on keyword and optional location."""
        pass
