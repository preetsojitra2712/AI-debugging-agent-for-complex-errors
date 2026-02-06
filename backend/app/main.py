"""
main.py — FastAPI application with REST and SSE endpoints.
"""

from __future__ import annotations

import json
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .config import settings
from .models import DebugRequest, DebugResponse, ProgressEvent
from .debugger import run_debug_pipeline, debug_error
from . import you_client

# ── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
)
logger = logging.getLogger(__name__)

# ── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Systems Optimization Copilot",
    description="AI-powered debugger for CUDA, C++, and linker errors.",
    version="0.1.0",
)

# CORS — allow the Next.js dev server and production origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Lifecycle ────────────────────────────────────────────────────────────────


@app.on_event("startup")
async def startup() -> None:
    logger.info("Validating configuration…")
    try:
        settings.validate()
        logger.info("Configuration OK ✓")
    except EnvironmentError as exc:
        logger.warning("Config warning: %s", exc)


@app.on_event("shutdown")
async def shutdown() -> None:
    await you_client.close_client()
    logger.info("HTTP client closed.")


# ── Health ───────────────────────────────────────────────────────────────────


@app.get("/health")
async def health():
    return {"status": "ok"}


# ── POST /debug — simple JSON response ──────────────────────────────────────


@app.post("/debug", response_model=DebugResponse)
async def debug_endpoint(req: DebugRequest):
    """
    Accept an error log and return a structured debug response
    with analysis, solution, and sources.
    """
    logger.info("POST /debug — error_log length=%d", len(req.error_log))
    try:
        result = await debug_error(req.error_log, req.context)
        return result
    except Exception as exc:
        logger.exception("Pipeline error")
        raise HTTPException(status_code=500, detail=str(exc))


# ── POST /debug/stream — Server-Sent Events ─────────────────────────────────


@app.post("/debug/stream")
async def debug_stream_endpoint(req: DebugRequest):
    """
    Same pipeline but streamed as SSE events so the frontend can show
    real-time progress.

    Event types:
        • progress  — { step, detail }
        • result    — full DebugResponse JSON
        • error     — { message }
    """

    async def event_generator():
        try:
            async for event in run_debug_pipeline(req.error_log, req.context):
                if isinstance(event, ProgressEvent):
                    payload = json.dumps(event.model_dump())
                    yield f"event: progress\ndata: {payload}\n\n"
                elif isinstance(event, DebugResponse):
                    payload = json.dumps(event.model_dump())
                    yield f"event: result\ndata: {payload}\n\n"
        except Exception as exc:
            logger.exception("Stream error")
            error_payload = json.dumps({"message": str(exc)})
            yield f"event: error\ndata: {error_payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # disable nginx buffering
        },
    )
