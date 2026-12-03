import pytest
from pydantic import ValidationError
from sqlalchemy import select

from app.ai.provider import AIProviderError, AIProviderUnavailable, OpenAIAnalysisProvider
from app.models.enums import UserRole
from app.models.ticket import Ticket
from app.models.ticket_analysis import TicketAnalysis
from app.models.user import User
from app.schemas.ai import AIAnalysisOutput
from app.services.ai_service import AIAnalysisService

MOCK_OUTPUT = AIAnalysisOutput.model_validate(
    {
        "category": "Bug report",
        "priority": "High",
        "sentiment": "Frustrated",
        "summary": "Customer receives an error when signing in.",
        "suggested_response": "Thank you for reporting this. Please share the error details.",
        "key_information": {
            "main_issue": "Sign-in error",
            "product_references": ["Authentication"],
            "important_dates": [],
            "error_messages": ["AUTH-500"],
            "other_details": [],
        },
    }
)


class MockAIProvider:
    model = "mock-model"

    def __init__(self, output=MOCK_OUTPUT, error: AIProviderError | None = None) -> None:
        self.output = output
        self.error = error

    async def analyze(self, **kwargs) -> AIAnalysisOutput:
        if self.error:
            raise self.error
        return self.output


@pytest.mark.asyncio
async def test_missing_openai_credentials():
    provider = OpenAIAnalysisProvider(api_key="", model="test-model")
    with pytest.raises(AIProviderUnavailable):
        await provider.analyze("Subject", "Description", "Customer", None)


def test_structured_output_validation():
    with pytest.raises(ValidationError):
        AIAnalysisOutput.model_validate(
            {
                "category": "Unknown",
                "priority": "High",
                "sentiment": "Neutral",
                "summary": "Summary",
                "suggested_response": "Response",
                "key_information": {"main_issue": "Issue"},
            }
        )


@pytest.mark.asyncio
async def test_successful_analysis_persists_history(test_session):
    ticket = Ticket(
        subject="Login error",
        description="AUTH-500 appears when signing in",
        customer_name="Test Customer",
        customer_email="test@example.com",
    )
    test_session.add(ticket)
    await test_session.flush()

    actor = User(
        full_name="Test Administrator",
        email="admin@example.com",
        role=UserRole.ADMIN,
        is_active=True,
        password_hash="not-used",
    )
    test_session.add(actor)
    await test_session.commit()

    service = AIAnalysisService(test_session, MockAIProvider())
    analysis = await service.analyze(ticket.id, actor)

    assert str(analysis.status) == "COMPLETED"
    assert str(analysis.category) == "Bug report"
    assert str(analysis.priority) == "High"
    assert analysis.key_information["main_issue"] == "Sign-in error"

    history = await service.history(ticket.id, actor)
    assert len(history) == 1
    assert isinstance(history[0], TicketAnalysis)


@pytest.mark.asyncio
async def test_failed_analysis_persists_failed_record(test_session):
    ticket = Ticket(
        subject="Billing issue",
        description="Invoice total is incorrect",
        customer_name="Test Customer",
        customer_email="test@example.com",
    )
    test_session.add(ticket)
    await test_session.flush()

    actor = await test_session.scalar(
        select(User).where(User.email == "admin@example.com")
    )
    if actor is None:
        actor = User(
            full_name="Test Administrator",
            email="admin@example.com",
            role=UserRole.ADMIN,
            is_active=True,
            password_hash="not-used",
        )
        test_session.add(actor)
        await test_session.commit()

    service = AIAnalysisService(
        test_session,
        MockAIProvider(error=AIProviderError("Provider unavailable")),
    )
    with pytest.raises(AIProviderError):
        await service.analyze(ticket.id, actor)

    latest = await service.latest(ticket.id, actor)
    assert latest is not None
    assert str(latest.status) == "FAILED"
    assert latest.error_message == "Provider unavailable"
