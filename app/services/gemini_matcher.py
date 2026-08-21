import json
import logging
from typing import Dict, Any
import httpx

from app.config import settings
from app.models.schemas import GeminiMatchAnalysis

logger = logging.getLogger("job_agent.gemini")


class GeminiResumeMatcher:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.get_gemini_key()

    async def analyze_match(self, resume_text: str, job_description: str, job_title: str = None) -> GeminiMatchAnalysis:
        """Analyze fit between resume and job description using Google Gemini API."""
        if not self.api_key:
            logger.warning("GEMINI_API_KEY not configured. Falling back to local heuristic matching.")
            return self._heuristic_match(resume_text, job_description, job_title)

        prompt = f"""
You are an expert technical recruiter and resume reviewer. 
Compare the candidate's resume text with the target job description and provide a structured evaluation in JSON format.

Job Title: {job_title or 'Not specified'}
Job Description:
{job_description[:3000]}

Candidate Resume:
{resume_text[:4000]}

Return EXCLUSIVELY a JSON object matching this exact schema (no markdown, no wrappers):
{{
  "match_score": 85.0,
  "fit_level": "Good",
  "key_matching_skills": ["Python", "FastAPI", "SQL"],
  "missing_critical_skills": ["Kubernetes", "AWS"],
  "strengths": ["Strong backend experience", "API design skills"],
  "improvement_areas": ["Add cloud deployment metrics"],
  "tailored_summary": "The candidate is a strong fit for this backend developer position with extensive FastAPI experience.",
  "recommended_cover_letter_opening": "I am excited to submit my application for the Backend Developer position..."
}}
"""

        try:
            # Try Google Gemini REST API v1beta / v1 Endpoint directly via httpx for reliable async call
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
            payload = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "temperature": 0.2,
                    "responseMimeType": "application/json"
                }
            }

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload)
                if response.status_code == 200:
                    res_data = response.json()
                    candidates = res_data.get("candidates", [])
                    if candidates:
                        text_resp = candidates[0]["content"]["parts"][0]["text"]
                        # Clean potential markdown fences
                        cleaned_json = text_resp.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                        parsed = json.loads(cleaned_json)
                        return GeminiMatchAnalysis(**parsed)
                else:
                    logger.error(f"Gemini API error {response.status_code}: {response.text}")
        except Exception as e:
            logger.error(f"Exception during Gemini API matching call: {e}")

        return self._heuristic_match(resume_text, job_description, job_title)

    def _heuristic_match(self, resume_text: str, job_description: str, job_title: str = None) -> GeminiMatchAnalysis:
        """Fallback matching logic when Gemini API key is missing or unavailable."""
        resume_words = set(resume_text.lower().split())
        jd_words = [w.strip(",.()[]") for w in job_description.lower().split() if len(w) > 3]
        
        matches = [w for w in set(jd_words) if w in resume_words]
        score = min(100.0, round((len(matches) / max(1, len(set(jd_words)))) * 150.0, 1))

        if score >= 80:
            fit = "Excellent"
        elif score >= 60:
            fit = "Good"
        elif score >= 40:
            fit = "Moderate"
        else:
            fit = "Poor"

        key_skills = list(set([w.capitalize() for w in matches[:5]])) or ["General Skills"]
        missing = [w.capitalize() for w in set(jd_words) - resume_words][:4]

        return GeminiMatchAnalysis(
            match_score=score,
            fit_level=fit,
            key_matching_skills=key_skills,
            missing_critical_skills=missing,
            strengths=["Keywords match job requirements"],
            improvement_areas=["Highlight domain-specific metrics in resume"],
            tailored_summary=f"Automated evaluation shows a {fit.lower()} alignment ({score}%) with the specified job description.",
            recommended_cover_letter_opening=f"I am writing to express my enthusiastic interest in the {job_title or 'open position'}."
        )


gemini_matcher = GeminiResumeMatcher()
