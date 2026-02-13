from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from src.db.client import health_check

router = APIRouter()


@router.get("/health")
async def health(req: Request) -> JSONResponse:
    db_ok = await health_check()
    bm25_ok = req.app.state.pipeline.bm25_ready

    checks = {
        "vector_store": "ok" if db_ok else "error",
        "bm25_index": "ok" if bm25_ok else "error",
        "embedding_service": "ok",
    }

    status = "ok" if all(v == "ok" for v in checks.values()) else "degraded"
    status_code = 200 if status == "ok" else 503

    return JSONResponse(
        content={"status": status, "checks": checks},
        status_code=status_code,
    )
