from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


# ──────────────────────────────────────────────
# Event schemas
# ──────────────────────────────────────────────

class EventCreate(BaseModel):
    name: str = Field(..., min_length=1, description="Must be unique")
    total_seats: int = Field(..., gt=0, description="Must be greater than 0")
    event_date: datetime = Field(..., description="Must be in the future")

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Event name cannot be blank")
        return v.strip()

    @field_validator("event_date")
    @classmethod
    def date_must_be_future(cls, v: datetime) -> datetime:
        # make both sides timezone-aware for comparison
        now = datetime.now(v.tzinfo) if v.tzinfo else datetime.utcnow()
        if v <= now:
            raise ValueError("event_date must be in the future")
        return v


class EventResponse(BaseModel):
    id: str
    name: str
    total_seats: int
    available_seats: int
    total_registrations: int
    event_date: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────
# Registration schemas
# ──────────────────────────────────────────────

class RegistrationCreate(BaseModel):
    event_id: str
    user_name: str = Field(..., min_length=1)

    @field_validator("user_name")
    @classmethod
    def user_name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("user_name cannot be blank")
        return v.strip()


class RegistrationResponse(BaseModel):
    id: str
    event_id: str
    user_name: str
    registered_at: datetime
    is_cancelled: bool
    cancelled_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
