from abc import ABC, abstractmethod
from typing import List
from models import JobPost, SearchQuery

class BaseScraper(ABC):
    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    async def search_jobs(self, query: SearchQuery) -> List[JobPost]:
        """Fetch jobs matching the given query."""
        pass
