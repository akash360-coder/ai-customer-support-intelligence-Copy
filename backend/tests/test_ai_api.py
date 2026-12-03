import pytest

from app.api.dependencies import get_ai_analysis_service
from app.main import app
from app.schemas.ai import AIAnalysisOutput
from app.services.ai_service import AIAnalysisService


class MockAIProvider:
    model = "mock-model"

    async def analyze(self, **kwargs) -> AIAnalysisOutput:
        return AIAnalysisOutput.model_validate(
            {
                "category": "Bug report",
                "priority": "High",
                "sentiment": "Frustrated",
                "summary": "Customer receives an application error.",
                "suggested_response": "Thank you. Please share the error details.",
                "key_information": {
                    "main_issue": "Application error",
                    "product_references": [],
                    "important_dates": [],
                    "error_messages": ["APP-12"],
                    "other_details": [],
                },
            }
        )


@pytest.mark.asyncio
async def test_ai_analysis_success_api(client, test_session):
    ticket_response = await client.post(
        "/api/v1/tickets",
        json={
            "subject": "App crashes",
            "description": "The app crashes with error APP-12.",
            "customer_name": "Customer",
            "customer_email": "customer@example.com",
        },
    )
    ticket_id = ticket_response.json()["id"]

    async def override_service():
        return AIAnalysisService(test_session, MockAIProvider())

    app.dependency_overrides[get_ai_analysis_service] = override_service
    try:
        response = await client.post(f"/api/v1/tickets/{ticket_id}/ai-analysis")
        latest = await client.get(
            f"/api/v1/tickets/{ticket_id}/ai-analysis/latest"
        )
        history = await client.get(
            f"/api/v1/tickets/{ticket_id}/ai-analysis/history"
        )
    finally:
        app.dependency_overrides.pop(get_ai_analysis_service, None)

    assert response.status_code == 201
    assert response.json()["status"] == "COMPLETED"
    assert latest.status_code == 200
    assert latest.json()["category"] == "Bug report"
    assert history.status_code == 200
    assert len(history.json()) >= 1


@pytest.mark.asyncio
async def test_ai_analysis_requires_authentication(client):
    app.dependency_overrides.clear()
    response = await client.post(
        "/api/v1/tickets/00000000-0000-0000-0000-000000000000/ai-analysis",
        headers={"Authorization": ""},
    )
    assert response.status_code == 401
