import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.db.storage import Storage, get_storage
from src.app.models import CreateEventRequest, Event, MessageType, CreateEventResponse, Message, MessageSummary
from src.app.event_rules.rules_engine import RulesEngine
from src.app.message_service import MessageService
from src.app.db.db_init import get_session


logger = logging.getLogger(__name__)

CONFIG_PATH = "rules_config.yaml"

events_router = APIRouter()

@events_router.post("/events", response_model=CreateEventResponse)
async def create_event(create_event_request: CreateEventRequest, session: AsyncSession = Depends(get_session)):
    storage: Storage = await get_storage(session)

    # Save Event
    try:
        event_id = await storage.save_event(create_event_request)
    except Exception as e:
        logger.error(f"Failed to save event: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to save event: {str(e)}"
        )

    event = Event(
        event_id=event_id,
        user_id=create_event_request.user_id,
        event_type=create_event_request.event_type,
        event_timestamp=create_event_request.event_timestamp,
        properties=create_event_request.properties,
        user_traits=create_event_request.user_traits
    )

    # Evaluate Rules
    try:
        rules_engine = RulesEngine(config_path=CONFIG_PATH, storage=storage)
        create_messages = await rules_engine.evaluate(event)
    except Exception as e:
        logger.error(f"Failed to evaluate rules: {e}", exc_info=True)
        create_messages = []

    if not create_messages:
        return CreateEventResponse(
            event_id=event_id,
            messages=[]
        )

    # Save Messages
    try:
        message_ids = await storage.store_messages(create_messages)
    except Exception as e:
        logger.error(f"Failed to save messages: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to save messages: {str(e)}"
        )

    # Send Messages (only SEND type)
    sent_messages = [Message(
        message_id=message_id,
        **create_message.model_dump(),
    ) for create_message, message_id in zip(create_messages, message_ids) if create_message.message_type == MessageType.SEND]

    if sent_messages:
        try:
            message_service = MessageService()
            await message_service.send_messages(sent_messages)
        except Exception as e:
            logger.error(f"Failed to send messages: {e}", exc_info=True)
    
    message_summaries = [
        MessageSummary(
            message_id=msg_id,
            template_name=msg.template_name,
            channel=msg.channel,
            message_type=msg.message_type,
            reason=msg.reason
        )
        for msg, msg_id in zip(create_messages, message_ids)
    ]
    
    return CreateEventResponse(
        event_id=event_id,
        messages=message_summaries
    )
