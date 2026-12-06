from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TeamCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = True

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class TeamUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: object) -> object:
        if value is None:
            raise ValueError("Team name cannot be null")
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("is_active", mode="before")
    @classmethod
    def reject_null_active_state(cls, value: object) -> object:
        if value is None:
            raise ValueError("Team active status cannot be null")
        return value

    @model_validator(mode="after")
    def require_changes(self) -> "TeamUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one team field must be provided")
        return self


class TeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
