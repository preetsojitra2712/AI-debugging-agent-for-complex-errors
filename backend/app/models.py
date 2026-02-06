"""
Pydantic models for request / response validation.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


# ── Request ──────────────────────────────────────────────────────────────────


class DebugRequest(BaseModel):
    """Payload sent by the frontend."""

    error_log: str = Field(
        ...,
        min_length=1,
        description="Raw terminal / compiler error output to diagnose.",
        json_schema_extra={"example": "nvcc fatal : Could not open output file 'a.out'"},
    )
    context: Optional[str] = Field(
        default=None,
        description="Optional extra context (OS, toolchain version, build command, etc.).",
    )


# ── Response ─────────────────────────────────────────────────────────────────


class Source(BaseModel):
    """A single reference source used during analysis."""

    title: str
    url: str
    snippet: str = ""


class DebugResponse(BaseModel):
    """Final structured answer returned by the API."""

    analysis: str = Field(
        ..., description="Root-cause analysis of the error."
    )
    solution: str = Field(
        ..., description="Step-by-step fix instructions."
    )
    sources: list[Source] = Field(
        default_factory=list,
        description="Web sources referenced during research.",
    )


# ── SSE progress events ─────────────────────────────────────────────────────


class ProgressEvent(BaseModel):
    """
    Lightweight event pushed over SSE so the frontend can show
    a real-time "Thinking" progress indicator.
    """

    step: str  # e.g. "searching", "reading_docs", "reasoning", "done"
    detail: str = ""
