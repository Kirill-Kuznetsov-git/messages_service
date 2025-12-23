# src/app/db/storage.py

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.app.models import CreateEventRequest, Event, EventType, CreateMessage, EventWithMessages, MessageChannel, MessageTemplateName, MessageType, Message
from src.app.db.models import EventDB, MessageDB
import json


class Storage:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    
    async def save_event(self, event: CreateEventRequest) -> EventDB:
        db_event = EventDB(
            user_id=event.user_id,
            event_type=event.event_type.value,
            event_timestamp=event.event_timestamp,
            properties=json.dumps(event.properties),
            user_traits=json.dumps(event.user_traits)
        )
        
        self.session.add(db_event)
        await self.session.flush()
        event_id = db_event.id
        await self.session.commit()
        return event_id
    
    async def get_user_events(self, user_id: str, event_type: EventType) -> list[Event]:
        query = select(EventDB).where(
            EventDB.user_id == user_id,
            EventDB.event_type == event_type.value
        )
        
        result = await self.session.execute(query)
        db_events = result.scalars().all()
        
        return [
            Event(
                event_id=db_event.id,
                user_id=db_event.user_id,
                event_type=EventType(db_event.event_type),
                event_timestamp=db_event.event_timestamp,
                properties=json.loads(db_event.properties),
                user_traits=json.loads(db_event.user_traits)
            )
            for db_event in db_events
        ]
    
    async def store_messages(self, create_messages: list[CreateMessage]) -> list[int]:
        db_messages = [MessageDB(
            user_id=create_message.user_id,
            event_id=create_message.event_id,
            message_type=create_message.message_type.value,
            template_name=create_message.template_name.value,
            channel=create_message.channel.value,
            reason=create_message.reason
        ) for create_message in create_messages]
        
        self.session.add_all(db_messages)
        await self.session.flush()
        message_ids = [message.id for message in db_messages]
        await self.session.commit()
        return message_ids
    
    async def get_last_sent_message(self, user_id: str, template_name: MessageTemplateName) -> Message | None:
        query = select(MessageDB).where(MessageDB.user_id == user_id, MessageDB.template_name == template_name.value, MessageDB.message_type == MessageType.SEND.value).order_by(MessageDB.timestamp.desc()).limit(1)
        result = await self.session.execute(query)
        db_message = result.scalar_one_or_none()
        if db_message:
            return Message(
                message_id=db_message.id,
                user_id=db_message.user_id,
                event_id=db_message.event_id,
                message_type=MessageType(db_message.message_type),
                template_name=MessageTemplateName(db_message.template_name),
                channel=MessageChannel(db_message.channel),
                timestamp=db_message.timestamp,
                reason=db_message.reason)
        return None

    async def get_sent_messages(self, user_id: str, template_name: MessageTemplateName) -> list[Message]:
        query = select(MessageDB).where(MessageDB.user_id == user_id, MessageDB.template_name == template_name.value, MessageDB.message_type == MessageType.SEND.value)
        result = await self.session.execute(query)
        db_messages = result.scalars().all()
        return [Message(
            message_id=db_message.id,
            user_id=db_message.user_id,
            event_id=db_message.event_id,
            message_type=MessageType(db_message.message_type),
            template_name=MessageTemplateName(db_message.template_name),
            channel=MessageChannel(db_message.channel),
            timestamp=db_message.timestamp,
            reason=db_message.reason) for db_message in db_messages
        ]

    async def get_events_with_messages(
        self, user_id: str, limit: int = 100, offset: int = 0
    ) -> list[EventWithMessages]:
        query = (
            select(EventDB)
            .options(joinedload(EventDB.messages))
            .where(EventDB.user_id == user_id)
            .order_by(EventDB.event_timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        
        result = await self.session.execute(query)
        db_events = result.unique().scalars().all()

        return [
            EventWithMessages(
                event=Event(
                    event_id=db_event.id,
                    user_id=db_event.user_id,
                    event_type=EventType(db_event.event_type),
                    event_timestamp=db_event.event_timestamp,
                    properties=json.loads(db_event.properties) if db_event.properties else {},
                    user_traits=json.loads(db_event.user_traits) if db_event.user_traits else {}
                ),
                messages=[
                    Message(
                        message_id=msg.id,
                        user_id=msg.user_id,
                        event_id=msg.event_id,
                        message_type=MessageType(msg.message_type),
                        template_name=MessageTemplateName(msg.template_name),
                        channel=MessageChannel(msg.channel),
                        timestamp=msg.timestamp,
                        reason=msg.reason
                    )
                    for msg in db_event.messages
                ]
            )
            for db_event in db_events
        ]

async def get_storage(session: AsyncSession) -> Storage:
    return Storage(session)
