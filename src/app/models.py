from pydantic import BaseModel, Field, field_validator
from enum import Enum
from datetime import timezone

from datetime import datetime

class EventType(Enum):
    SIGNUP_COMPLETED = "signup_completed"
    LINK_BANK_SUCCESS = "link_bank_success"
    PAYMENT_INITIATED = "payment_initiated"
    PAYMENT_FAILED = "payment_failed"

class MessageChannel(Enum):
    EMAIL = "email"
    SMS = "sms"
    INTERNAL_ALERT = "internal_alert"

class MessageTemplateName(Enum):
    WELCOME_EMAIL = "welcome_email"
    BANK_LINK_NUDGE_SMS = "bank_link_nudge_sms"
    INSUFFICIENT_FUNDS_EMAIL = "insufficient_funds_email"
    HIGH_RISK_ALERT = "high_risk_alert"

class MessageType(Enum):
    SEND = "send"
    SUPPRESS = "suppress"

class CreateMessage(BaseModel):
    user_id: str
    event_id: int
    message_type: MessageType
    template_name: MessageTemplateName
    channel: MessageChannel
    timestamp: datetime
    reason: str

    @field_validator('timestamp', mode='after')
    @classmethod
    def ensure_utc_timezone(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        else:
            return v.astimezone(timezone.utc)

class Message(CreateMessage):
    message_id: int

class CreateEventRequest(BaseModel):
    user_id: str
    event_type: EventType
    event_timestamp: datetime
    properties: dict = Field(default_factory=dict)
    user_traits: dict = Field(default_factory=dict)

    @field_validator('event_timestamp', mode='after')
    @classmethod
    def ensure_utc_timezone(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        else:
            return v.astimezone(timezone.utc)

class Event(CreateEventRequest):
    event_id: int

class MessageSummary(BaseModel):
    message_id: int
    template_name: MessageTemplateName
    channel: MessageChannel
    message_type: MessageType
    reason: str

class CreateEventResponse(BaseModel):
    event_id: int
    messages: list[MessageSummary]

class EventWithMessages(BaseModel):
    event: Event
    messages: list[Message]