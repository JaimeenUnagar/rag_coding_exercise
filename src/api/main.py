from contextlib import asynccontextmanager

import structlog
from dotenv import load_dotenv

load_dotenv()  # must run before any src.* imports that read settings

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from src.api.middleware import RequestLoggingMiddleware  # noqa: E402
from src.api.routes import cards, health, query  # noqa: E402
from src.config.settings import settings  # noqa: E402
from src.db.client import close_pool, init_pool  # noqa: E402
from src.pipeline.rag_pipeline import RAGPipeline  # noqa: E402

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("startup_begin")
    await init_pool(settings.database_url)

    pipeline = RAGPipeline()
    app.state.pipeline = pipeline

    logger.info("bm25_index_building")
    await pipeline.build_bm25_index()
    logger.info("bm25_index_ready")

    logger.info("startup_complete")
    yield

    await close_pool()
    logger.info("shutdown_complete")


app = FastAPI(
    title="Credit Card RAG API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)

app.include_router(query.router, prefix="/api/v1")
app.include_router(cards.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")
