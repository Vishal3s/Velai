import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from app.services.apply_agent import apply_agent
from app.models.schemas import GeminiMatchAnalysis

@pytest.mark.asyncio
async def test_trigger_n8n_auto_apply_success():
    mock_analysis = GeminiMatchAnalysis(
        match_score=88.0,
        fit_level="Excellent",
        key_matching_skills=["Python", "FastAPI", "PostgreSQL"],
        missing_critical_skills=["Docker"],
        strengths=["Strong backend API experience"],
        improvement_areas=["Add Docker containerization experience"],
        tailored_summary="Experienced Python developer with FastAPI expertise.",
        recommended_cover_letter_opening="Dear Hiring Manager,"
    )

    user_info = {"full_name": "Jane Doe", "email": "jane@example.com", "phone": "1234567890"}
    job_info = {
        "id": 1,
        "title": "Backend Engineer",
        "company": "Acme Corp",
        "location": "Remote",
        "source_portal": "LinkedIn",
        "url": "https://linkedin.com/jobs/view/123"
    }

    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {"success": True, "message": "Workflow triggered"}

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        result = await apply_agent.trigger_n8n_auto_apply(
            user_info=user_info,
            job=job_info,
            match_analysis=mock_analysis,
            override_webhook_url="http://localhost:5678/webhook-test/fake-id"
        )

        assert result["status"] == "success"
        assert result["n8n_response"]["success"] is True
        assert result["payload_sent"]["candidate"]["email"] == "jane@example.com"
        assert result["payload_sent"]["job"]["title"] == "Backend Engineer"
