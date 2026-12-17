import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class NotificationBase(BaseModel):
    type: str = "instant_match"  # instant_match, daily_digest, application_update, system
    title: str
    message: str
    priority: str = "normal"  # critical, high, normal, low
    payload: dict[str, Any] = Field(default_factory=dict)
    job_id: uuid.UUID | None = None


class NotificationCreateRequest(NotificationBase):
    user_id: uuid.UUID


class NotificationResponse(NotificationBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    status: str  # pending, sent, delivered, failed, read
    sent_at: datetime | None = None
    read_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    total: int
    unread_count: int
    page: int
    size: int
    total_pages: int


class UnreadCountResponse(BaseModel):
    unread_count: int
