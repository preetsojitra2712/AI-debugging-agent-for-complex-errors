"""
debugger.py — Multi-step orchestrator that drives the debugging workflow.

Pipeline:  Parse → Search → Filter → Scrape → Reason → Format
"""

from __future__ import annotations

import logging
import re
from typing import AsyncGenerator

from .models import DebugResponse, ProgressEvent, Source
from . import you_client

logger = logging.getLogger(__name__)


# ── Helpers ──────────────────────────────────────────────────────────────────


def _build_search_query(error_log: str) -> str:
    """
    Extract the most diagnostic line from a multi-line error log and
    turn it into a targeted search query.
    """
    lines = [ln.strip() for ln in error_log.strip().splitlines() if ln.strip()]

    # Heuristic: prefer lines that contain "error", "fatal", "undefined", "cannot"
    keywords = re.compile(
        r"(error|fatal|undefined|cannot|unresolved|failed|no such file|not found)",
        re.IGNORECASE,
    )
    diagnostic_lines = [ln for ln in lines if keywords.search(ln)]

    # Pick the first diagnostic line, or fall back to the first line
    key_line = diagnostic_lines[0] if diagnostic_lines else lines[0] if lines else error_log[:200]

    # Truncate very long lines
    key_line = key_line[:250]

    # Add domain context to improve search quality
    return f"{key_line} CUDA C++ fix site:stackoverflow.com OR site:github.com OR site:forums.developer.nvidia.com"


def _rank_hits(hits: list[dict]) -> list[dict]:
    """
    Simple relevance ranking — prefer StackOverflow, GitHub, NVIDIA forums.
    """
    priority_domains = [
        "stackoverflow.com",
        "github.com",
        "forums.developer.nvidia.com",
        "docs.nvidia.com",
    ]

    def _score(hit: dict) -> int:
        url = hit.get("url", "")
        for idx, domain in enumerate(priority_domains):
            if domain in url:
                return idx
        return len(priority_domains)

    return sorted(hits, key=_score)


def _format_context(contents: list[dict[str, str]]) -> str:
    """Combine scraped markdown pages into a single context block."""
    parts: list[str] = []
    for item in contents:
        url = item["url"]
        body = item["content"][:4000]  # cap per-page length
        parts.append(f"### Source: {url}\n{body}")
    return "\n\n---\n\n".join(parts)


# ── Main pipeline (streaming) ───────────────────────────────────────────────


async def run_debug_pipeline(
    error_log: str,
    extra_context: str | None = None,
) -> AsyncGenerator[ProgressEvent | DebugResponse, None]:
    """
    Async generator that yields ProgressEvents during execution and
    finally yields a single DebugResponse.
    """

    # ── Step 1: Parse & build query ──────────────────────────────────────
    yield ProgressEvent(step="parsing", detail="Extracting key error signatures…")
    query = _build_search_query(error_log)
    logger.info("Search query: %s", query)

    # ── Step 2: Search ───────────────────────────────────────────────────
    yield ProgressEvent(step="searching", detail=f"Searching You.com for: {query[:80]}…")
    try:
        hits = await you_client.search_web(query)
    except Exception as exc:
        logger.error("Search failed: %s", exc)
        hits = []

    if not hits:
        yield ProgressEvent(step="searching", detail="No results found — will reason from error log alone.")

    # ── Step 3: Rank & filter ────────────────────────────────────────────
    yield ProgressEvent(step="filtering", detail=f"Ranking {len(hits)} results…")
    ranked = _rank_hits(hits)
    top_urls = [h["url"] for h in ranked if h.get("url")][:3]

    # Build sources list for the final response
    sources = [
        Source(
            title=h.get("title", "Untitled"),
            url=h.get("url", ""),
            snippet=h.get("description", h.get("snippet", ""))[:300],
        )
        for h in ranked[:5]
    ]

    # ── Step 4: Scrape content ───────────────────────────────────────────
    scraped_context = ""
    if top_urls:
        yield ProgressEvent(step="reading_docs", detail=f"Reading {len(top_urls)} pages…")
        try:
            contents = await you_client.extract_content(top_urls)
            scraped_context = _format_context(contents)
        except Exception as exc:
            logger.error("Contents extraction failed: %s", exc)

    # Append any extra user-provided context
    if extra_context:
        scraped_context += f"\n\n### User-Provided Context\n{extra_context}"

    # ── Step 5: Reason ───────────────────────────────────────────────────
    yield ProgressEvent(step="reasoning", detail="Agent is synthesising a solution…")
    try:
        answer = await you_client.reason_with_agent(error_log, scraped_context)
    except Exception as exc:
        logger.error("Agent reasoning failed: %s", exc)
        answer = (
            "I was unable to reach the reasoning agent. "
            "Please check your YOU_API_KEY and try again."
        )

    # ── Step 6: Format ───────────────────────────────────────────────────
    yield ProgressEvent(step="formatting", detail="Structuring final output…")

    # Try to split the agent answer into analysis vs. solution sections
    analysis, solution = _split_answer(answer)

    yield ProgressEvent(step="done", detail="Complete!")

    yield DebugResponse(
        analysis=analysis,
        solution=solution,
        sources=sources,
    )


# ── Non-streaming convenience wrapper ───────────────────────────────────────


async def debug_error(
    error_log: str,
    extra_context: str | None = None,
) -> DebugResponse:
    """Run the full pipeline and return just the final DebugResponse."""
    result: DebugResponse | None = None
    async for event in run_debug_pipeline(error_log, extra_context):
        if isinstance(event, DebugResponse):
            result = event
    if result is None:
        raise RuntimeError("Pipeline finished without producing a response.")
    return result


# ── Internal helpers ─────────────────────────────────────────────────────────


def _split_answer(answer: str) -> tuple[str, str]:
    """
    Best-effort split of the agent's free-form markdown answer into
    (analysis, solution) sections.
    """
    # Look for common section headers the agent tends to produce
    patterns = [
        r"(?i)##?\s*(?:root[- ]?cause|analysis)(.*?)(?=##?\s*(?:step|fix|solution|prevention)|$)",
        r"(?i)##?\s*(?:step[- ]?by[- ]?step|fix|solution)(.*?)(?=##?\s*(?:prevention|tip)|$)",
    ]

    analysis = answer
    solution = ""

    analysis_match = re.search(patterns[0], answer, re.DOTALL)
    solution_match = re.search(patterns[1], answer, re.DOTALL)

    if analysis_match:
        analysis = analysis_match.group(1).strip()
    if solution_match:
        solution = solution_match.group(1).strip()

    # Fallback: if we couldn't split, put everything in analysis
    if not solution:
        mid = len(answer) // 2
        # Try to find a paragraph break near the midpoint
        break_pos = answer.find("\n\n", mid - 200, mid + 200)
        if break_pos != -1:
            analysis = answer[:break_pos].strip()
            solution = answer[break_pos:].strip()
        else:
            analysis = answer
            solution = "See analysis above for detailed fix instructions."

    return analysis, solution
