import json
from typing import Protocol

from openai import APIConnectionError, APIError, APITimeoutError, AsyncOpenAI, RateLimitError
from pydantic import ValidationError as PydanticValidationError

from app.core.config import get_settings
from app.schemas.ai import AIAnalysisOutput


class AIProviderError(RuntimeError):
    pass


class AIProviderUnavailable(AIProviderError):
    pass


class AIAnalysisProvider(Protocol):
    async def analyze(
        self,
        subject: str,
        description: str,
        customer_name: str,
        category_hint: str | None,
    ) -> AIAnalysisOutput: ...


class OpenAIAnalysisProvider:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.openai_api_key
        self.model = model or settings.openai_model
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else settings.openai_timeout_seconds
        )

    async def analyze(
        self,
        subject: str,
        description: str,
        customer_name: str,
        category_hint: str | None,
    ) -> AIAnalysisOutput:
        if not self.api_key:
            raise AIProviderUnavailable(
                "AI analysis is unavailable because OPENAI_API_KEY is not configured"
            )

        client = AsyncOpenAI(
            api_key=self.api_key,
            timeout=self.timeout_seconds,
        )
        system_prompt = (
            "Analyze a customer support ticket. Use only facts present in the ticket. "
            "Do not invent details. Return JSON matching the requested structure exactly."
        )
        user_prompt = (
            f"Subject: {subject}\n"
            f"Customer name: {customer_name}\n"
            f"Existing category: {category_hint or 'None'}\n"
            f"Description:\n{description}"
        )
        schema = {
            "category": ["Technical issue", "Billing", "Account access", "Product inquiry",
                         "Feature request", "Bug report", "Other"],
            "priority": ["Low", "Medium", "High", "Critical"],
            "sentiment": ["Positive", "Neutral", "Negative", "Frustrated"],
            "summary": "short factual summary",
            "suggested_response": "professional draft response",
            "key_information": {
                "main_issue": "main issue",
                "product_references": ["only references present"],
                "important_dates": ["only dates present"],
                "error_messages": ["only errors present"],
                "other_details": ["only useful details present"],
            },
        }
        try:
            completion = await client.chat.completions.create(
                model=self.model,
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"{json.dumps(schema)}\n\nTicket:\n{user_prompt}"},
                ],
            )
            content = completion.choices[0].message.content
            if not content:
                raise AIProviderError("The AI provider returned an empty response")
            parsed = json.loads(content)
            return AIAnalysisOutput.model_validate(parsed)
        except (APIConnectionError, APITimeoutError) as exc:
            raise AIProviderError(
                "The AI provider timed out or could not be reached"
            ) from exc
        except RateLimitError as exc:
            raise AIProviderError("The AI provider rate limit was exceeded") from exc
        except APIError as exc:
            raise AIProviderError(
                "The AI provider rejected or could not complete the request"
            ) from exc
        except PydanticValidationError as exc:
            raise AIProviderError("The AI provider returned invalid structured output") from exc
        except json.JSONDecodeError as exc:
            raise AIProviderError("The AI provider returned invalid JSON") from exc
