import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, uuid_pk
from app.models.enums import TicketPriority, TicketStatus

if TYPE_CHECKING:
    from app.models.support_team import SupportTeam
    from app.models.ticket_analysis import TicketAnalysis
    from app.models.user import User


class Ticket(TimestampMixin, Base):
    __tablename__ = "tickets"

    id: Mapped[uuid.UUID] = uuid_pk()
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    customer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    customer_email: Mapped[str] = mapped_column(String(320), nullable=False)
    status: Mapped[TicketStatus] = mapped_column(
        String(30),
        default=TicketStatus.OPEN,
        nullable=False,
    )
    priority: Mapped[TicketPriority] = mapped_column(
        String(20),
        default=TicketPriority.MEDIUM,
        nullable=False,
    )
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    assigned_team_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("support_teams.id", ondelete="SET NULL"),
        nullable=True,
    )
    assigned_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    assigned_team: Mapped["SupportTeam | None"] = relationship(back_populates="tickets")
    assigned_user: Mapped["User | None"] = relationship(foreign_keys=[assigned_user_id])
    analyses: Mapped[list["TicketAnalysis"]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_tickets_status", "status"),
        Index("ix_tickets_priority", "priority"),
        Index("ix_tickets_assigned_team_id", "assigned_team_id"),
        Index("ix_tickets_assigned_user_id", "assigned_user_id"),
        Index("ix_tickets_created_at", "created_at"),
    )
