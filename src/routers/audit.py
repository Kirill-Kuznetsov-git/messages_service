from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.db.storage import Storage, get_storage
from src.app.models import EventWithMessages
from src.app.db.db_init import get_session


audit_router = APIRouter()

@audit_router.get("/audit/{user_id}", response_model=list[EventWithMessages])
async def audit_user(
    user_id: str,
    limit: int = 100,
    offset: int = 0,
    session: AsyncSession = Depends(get_session)
):
    storage: Storage = await get_storage(session)
    events_with_messages: list[EventWithMessages] = await storage.get_events_with_messages(user_id, limit, offset)
    return events_with_messages
