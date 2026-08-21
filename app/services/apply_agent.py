import logging
from typing import Dict, Any
from app.models.schemas import GeminiMatchAnalysis

logger = logging.getLogger("job_agent.apply")


class ApplicationAgent:
    """Agent assisting in job application preparation and tracking."""

    async def prepare_application_package(self, user_info: dict, job: dict, match_analysis: GeminiMatchAnalysis) -> Dict[str, Any]:
        """Generate tailored application package including custom cover letter and checklist."""
        cover_letter = f"""
{match_analysis.recommended_cover_letter_opening}

With my experience in {', '.join(match_analysis.key_matching_skills[:3])}, I am confident in my ability to contribute effectively to {job.get('company', 'your company')}.

{match_analysis.tailored_summary}

Key Highlights:
- {match_analysis.strengths[0] if match_analysis.strengths else 'Strong domain experience'}

Thank you for considering my application.

Sincerely,
{user_info.get('full_name', 'Applicant')}
"""
        return {
            "job_id": job.get("id"),
            "job_title": job.get("title"),
            "company": job.get("company"),
            "match_score": match_analysis.match_score,
            "generated_cover_letter": cover_letter.strip(),
            "checklist": [
                "Verify resume contact info",
                f"Highlight missing skills if applicable: {', '.join(match_analysis.missing_critical_skills[:2])}",
                "Review generated cover letter"
            ]
        }


apply_agent = ApplicationAgent()
