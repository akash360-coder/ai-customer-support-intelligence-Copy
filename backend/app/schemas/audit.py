from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ticket_id: UUID | None
    entity_type: str
    entity_id: UUID | None
    actor_id: UUID | None
    action: str
    previous_value: str | None
    new_value: str | None
    created_at: datetime
