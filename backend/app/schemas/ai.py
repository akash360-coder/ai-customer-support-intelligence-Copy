from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AIPriority, AnalysisCategory, AnalysisStatus, Sentiment


class ExtractedKeyInformation(BaseModel):
    main_issue: str = Field(min_length=1, max_length=2000)
    product_references: list[str] = Field(default_factory=list)
    important_dates: list[str] = Field(default_factory=list)
    error_messages: list[str] = Field(default_factory=list)
    other_details: list[str] = Field(default_factory=list)


class AIAnalysisOutput(BaseModel):
    category: AnalysisCategory
    priority: AIPriority
    sentiment: Sentiment
    summary: str = Field(min_length=1, max_length=3000)
    suggested_response: str = Field(min_length=1, max_length=10000)
    key_information: ExtractedKeyInformation


class TicketAnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ticket_id: UUID
    category: AnalysisCategory | None
    priority: AIPriority | None
    sentiment: Sentiment | None
    summary: str | None
    suggested_response: str | None
    key_information: dict | None
    provider: str
    model: str
    status: AnalysisStatus
    error_message: str | None
    created_at: datetime
