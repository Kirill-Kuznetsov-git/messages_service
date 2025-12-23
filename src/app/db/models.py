from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, relationship
from datetime import datetime, timezone

class Base(DeclarativeBase):
    pass

class EventDB(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    event_timestamp = Column(DateTime, nullable=False)
    properties = Column(String, nullable=False)
    user_traits = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now(timezone.utc))

    messages = relationship(
        "MessageDB",
        back_populates="event"
    )

class MessageDB(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    message_type = Column(String, nullable=False)
    template_name = Column(String, nullable=False)
    channel = Column(String, nullable=False)
    reason = Column(String, nullable=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.now(timezone.utc))

    event = relationship(
        "EventDB",
        back_populates="messages"
    )
