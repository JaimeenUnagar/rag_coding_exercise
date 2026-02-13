from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from src.models.schemas import QueryRequest

router = APIRouter()


@router.post("/query/stream")
async def query_stream(request: QueryRequest, req: Request) -> StreamingResponse:
    pipeline = req.app.state.pipeline
    return StreamingResponse(
        pipeline.stream(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
