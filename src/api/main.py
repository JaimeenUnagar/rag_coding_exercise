import structlog
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.middleware import RequestLoggingMiddleware
from src.api.routes import cards, health, query
from src.config.settings import settings
from src.db.client import close_pool, init_pool
from src.pipeline.rag_pipeline import RAGPipeline
from src.services.vector_store import VectorStore

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────
    logger.info("startup_begin")

    await init_pool(settings.database_url)

    pipeline = RAGPipeline()
    app.state.pipeline = pipeline
    app.state.vector_store = pipeline._vector_store

    logger.info("bm25_index_building")
    await pipeline.build_bm25_index()
    logger.info("bm25_index_ready")

    logger.info("startup_complete")
    yield

    # ── Shutdown ─────────────────────────────────────────────
    await close_pool()
    logger.info("shutdown_complete")


app = FastAPI(
    title="Credit Card RAG API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow Next.js dev server and production frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RequestLoggingMiddleware)

# Routes
app.include_router(query.router, prefix="/api/v1")
app.include_router(cards.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")
