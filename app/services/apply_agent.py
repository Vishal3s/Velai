import logging
from typing import Dict, Any, Optional
import httpx
from app.config import settings
from app.models.schemas import GeminiMatchAnalysis

logger = logging.getLogger("job_agent.apply")


class ApplicationAgent:
    """Agent assisting in job application preparation, tracking, and n8n webhook automation."""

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

    async def trigger_n8n_auto_apply(
        self,
        user_info: dict,
        job: dict,
        match_analysis: GeminiMatchAnalysis,
        resume_filepath: Optional[str] = None,
        override_webhook_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """Trigger external n8n workflow webhook to perform automated job application."""
        webhook_url = override_webhook_url or settings.N8N_WEBHOOK_URL
        if not webhook_url:
            raise ValueError("No n8n Webhook URL configured in settings or environment (N8N_WEBHOOK_URL).")

        package = await self.prepare_application_package(user_info, job, match_analysis)

        full_name = user_info.get("full_name", "Applicant")
        name_parts = full_name.split(" ", 1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ""

        payload = {
            "event": "JOB_APPLICATION_REQUEST",
            "candidate": {
                "full_name": full_name,
                "first_name": first_name,
                "last_name": last_name,
                "email": user_info.get("email"),
                "phone": user_info.get("phone", ""),
                "skills": match_analysis.key_matching_skills,
                "resume_filepath": resume_filepath,
                "common_answers": {
                    "work_authorization": "Yes",
                    "requires_sponsorship": "No",
                    "notice_period": "Immediate",
                    "desired_salary": "Market Rate"
                }
            },
            "job": {
                "id": job.get("id"),
                "title": job.get("title"),
                "company": job.get("company"),
                "location": job.get("location"),
                "source_portal": job.get("source_portal"),
                "url": job.get("url")
            },
            "ai_application_package": {
                "match_score": match_analysis.match_score,
                "fit_level": match_analysis.fit_level,
                "cover_letter": package["generated_cover_letter"],
                "key_strengths": match_analysis.strengths,
                "missing_skills": match_analysis.missing_critical_skills
            }
        }

        logger.info(f"Triggering n8n webhook auto-apply for job '{job.get('title')}' at {webhook_url}")

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(webhook_url, json=payload)
                response.raise_for_status()
                
                try:
                    res_data = response.json()
                except Exception:
                    res_data = {"raw_response": response.text}

                return {
                    "status": "success",
                    "message": "n8n auto-apply webhook triggered successfully",
                    "webhook_url": webhook_url,
                    "n8n_response": res_data,
                    "payload_sent": payload
                }
        except httpx.HTTPStatusError as e:
            logger.error(f"n8n webhook returned error status {e.response.status_code}: {e.response.text}")
            return {
                "status": "error",
                "message": f"n8n webhook returned HTTP {e.response.status_code}",
                "detail": e.response.text
            }
        except Exception as e:
            logger.error(f"Failed to connect to n8n webhook: {e}")
            return {
                "status": "failed",
                "message": f"Failed to connect to n8n webhook: {str(e)}"
            }


apply_agent = ApplicationAgent()
