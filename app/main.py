from contextlib import asynccontextmanager
from fastapi import FastAPI
from qdrant_client import QdrantClient
import redis

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.api.routes_upload import router as upload_router
from app.api.routes_chat import router as chat_router

settings = get_settings()
logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} in {settings.ENVIRONMENT} mode")
    yield
    logger.info(f"Shutting down {settings.APP_NAME}")


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(upload_router)
app.include_router(chat_router)

@app.get("/health")
def health_check():
    status = {"status": "ok", "qdrant": "unknown", "redis": "unknown"}

    # Check Qdrant
    try:
        qdrant = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY)
        qdrant.get_collections()
        status["qdrant"] = "connected"
    except Exception as e:
        status["qdrant"] = f"error: {str(e)}"
        status["status"] = "degraded"

    # Check Redis
    try:
        r = redis.from_url(settings.REDIS_URL)
        r.ping()
        status["redis"] = "connected"
    except Exception as e:
        status["redis"] = f"error: {str(e)}"
        status["status"] = "degraded"

    return status