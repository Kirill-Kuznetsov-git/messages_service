import os
from dotenv import load_dotenv
import logging

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from src.app.db.models import Base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


logger = logging.getLogger(__name__)


engine = create_async_engine(
    DATABASE_URL,
)

async_session_maker = async_sessionmaker(
    engine
)


async def get_session() -> AsyncSession:
    async with async_session_maker() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Database error: {e}")
            raise

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    logger.info("Database initialized successfully")


async def close_db():
    await engine.dispose()
    logger.info("Database connection closed")
