import pytest
from app.scrapers.remoteok import RemoteOKScraper
from app.scrapers.aggregator import job_aggregator


@pytest.mark.asyncio
async def test_remoteok_scraper():
    scraper = RemoteOKScraper()
    results = await scraper.scrape(keyword="python", limit=2)
    assert isinstance(results, list)
    assert len(results) > 0
    assert "python" in results[0].title.lower() or "python" in results[0].description.lower() or "developer" in results[0].title.lower()


@pytest.mark.asyncio
async def test_job_aggregator():
    results = await job_aggregator.aggregate_jobs(keyword="python", limit_per_portal=1)
    assert isinstance(results, list)
    assert len(results) > 0
