# main.py

from fastapi import FastAPI
from contextlib import asynccontextmanager
import logging  # ← Импортируй!

from src.app.db.db_init import init_db, close_db
from src.routers.events import events_router
from src.routers.audit import audit_router

# ===== НАСТРОЙКА ЛОГИРОВАНИЯ =====
logging.basicConfig(
    level=logging.INFO,  # ← Уровень логирования
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()  # Вывод в консоль
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    
    yield
    
    await close_db()


app = FastAPI(
    title="Marketing Pipeline Service",
    lifespan=lifespan
)

app.include_router(events_router, tags=["Events"])
app.include_router(audit_router, tags=["Audit"])
