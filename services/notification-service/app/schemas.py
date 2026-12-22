from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    id: int
    event_id: str
    event_type: str
    title: str
    message: str
    recipient_user_id: int | None
    resource_type: str
    resource_id: int | None
    is_read: bool
    correlation_id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DomainEvent(BaseModel):
    event_id: str
    event_type: str
    timestamp: str | None = None
    correlation_id: str = "-"
    data: dict[str, Any]
