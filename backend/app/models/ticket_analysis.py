import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, uuid_pk
from app.models.enums import (
    AIPriority,
    AnalysisCategory,
    AnalysisStatus,
    Sentiment,
)

if TYPE_CHECKING:
    from app.models.ticket import Ticket


class TicketAnalysis(Base):
    __tablename__ = "ticket_analyses"

    id: Mapped[uuid.UUID] = uuid_pk()
    ticket_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
    )
    category: Mapped[AnalysisCategory | None] = mapped_column(String(50), nullable=True)
    priority: Mapped[AIPriority | None] = mapped_column(String(20), nullable=True)
    sentiment: Mapped[Sentiment | None] = mapped_column(String(20), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggested_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_information: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[AnalysisStatus] = mapped_column(
        String(20),
        default=AnalysisStatus.PENDING,
        nullable=False,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    ticket: Mapped["Ticket"] = relationship(back_populates="analyses")

    __table_args__ = (
        Index("ix_ticket_analyses_ticket_id", "ticket_id"),
        Index("ix_ticket_analyses_created_at", "created_at"),
    )
