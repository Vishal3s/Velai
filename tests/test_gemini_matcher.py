import pytest
from app.services.gemini_matcher import GeminiResumeMatcher
from app.models.schemas import GeminiMatchAnalysis


@pytest.mark.asyncio
async def test_gemini_resume_matcher_structure():
    matcher = GeminiResumeMatcher()
    resume_text = "Experienced Senior Python Engineer proficient in FastAPI, SQL, PostgreSQL, Docker, AWS, and REST APIs."
    job_desc = "We are seeking a Python Developer with FastAPI and SQL skills to build backend services."
    
    result = await matcher.analyze_match(resume_text=resume_text, job_description=job_desc, job_title="Python Developer")
    
    assert isinstance(result, GeminiMatchAnalysis)
    assert 0 <= result.match_score <= 100
    assert result.fit_level in ["Excellent", "Good", "Moderate", "Poor"]
    assert len(result.key_matching_skills) > 0
    assert result.tailored_summary is not None
    assert result.recommended_cover_letter_opening is not None
