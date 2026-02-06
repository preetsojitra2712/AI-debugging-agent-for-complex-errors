"""
you_client.py — Async wrapper around the three You.com APIs.

• search_web(query)          → You.com Search API
• extract_content(urls)      → You.com Contents API
• reason_with_agent(prompt)  → You.com Advanced Agents API
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from .config import settings

logger = logging.getLogger(__name__)

# ── Shared HTTP client (created once, reused) ───────────────────────────────

_client: httpx.AsyncClient | None = None


async def _get_client() -> httpx.AsyncClient:
    """Lazy-initialise a long-lived async HTTP client."""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=httpx.Timeout(settings.REQUEST_TIMEOUT))
    return _client


async def close_client() -> None:
    """Gracefully close the shared HTTP client."""
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()
        _client = None


# ── 1. You.com Search API ───────────────────────────────────────────────────


async def search_web(query: str) -> list[dict[str, Any]]:
    """
    Hit the You.com Search API and return a list of search hit dicts.

    Each hit looks like:
        { "title": str, "url": str, "snippet": str, "description": str }

    Raises httpx.HTTPStatusError on non-2xx responses.
    """
    client = await _get_client()
    headers = {"X-API-Key": settings.YDC_API_KEY}
    params = {"query": query}

    logger.info("You.com Search → %s", query)
    resp = await client.get(settings.SEARCH_URL, headers=headers, params=params)
    resp.raise_for_status()
    data = resp.json()

    # The Search API returns { "hits": [ ... ] }
    hits: list[dict[str, Any]] = data.get("hits", [])
    return hits[: settings.MAX_SEARCH_RESULTS]


# ── 2. You.com Contents API ─────────────────────────────────────────────────


async def extract_content(urls: list[str]) -> list[dict[str, str]]:
    """
    For each URL, call the You.com Contents API to get clean markdown text.

    Returns a list of { "url": str, "content": str } dicts.
    """
    client = await _get_client()
    headers = {"X-API-Key": settings.YDC_API_KEY}

    urls_to_scrape = urls[: settings.MAX_CONTENT_URLS]

    async def _fetch_one(url: str) -> dict[str, str]:
        try:
            resp = await client.get(
                settings.CONTENTS_URL,
                headers=headers,
                params={"url": url},
            )
            resp.raise_for_status()
            data = resp.json()
            # Contents API returns { "contents": "..." } with clean markdown
            return {"url": url, "content": data.get("contents", "")}
        except httpx.HTTPStatusError as exc:
            logger.warning("Contents API error for %s: %s", url, exc)
            return {"url": url, "content": ""}

    logger.info("You.com Contents → fetching %d URLs", len(urls_to_scrape))
    results = await asyncio.gather(*[_fetch_one(u) for u in urls_to_scrape])
    return list(results)


# ── 3. You.com Advanced Agents API ──────────────────────────────────────────


async def reason_with_agent(error_log: str, context: str) -> str:
    """
    Send the error log + scraped context to the You.com Advanced Agents API.

    The agent is instructed to use its built-in "research" and "compute"
    tools to produce a structured diagnosis.

    Returns the agent's final text answer.
    """
    client = await _get_client()

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.YOU_API_KEY}",
    }

    system_prompt = (
        "You are a senior systems engineer specialising in CUDA, C/C++ toolchains, "
        "and linker diagnostics. Given the error log and supporting documentation "
        "below, produce:\n"
        "1. **Root-cause analysis** — explain *why* the error occurs.\n"
        "2. **Step-by-step fix** — concrete commands or code changes.\n"
        "3. **Prevention tips** — how to avoid the issue in the future.\n\n"
        "Be precise, cite sources where possible, and prefer minimal changes."
    )

    user_message = (
        f"## Error Log\n```\n{error_log}\n```\n\n"
        f"## Supporting Documentation\n{context}"
    )

    # Express agent schema per You.com docs
    payload: dict[str, Any] = {
        "agent": "express",
        "stream": False,
        "input": f"{system_prompt}\n\n{user_message}",
        "tools": [{"type": "web_search"}],
    }

    logger.info("You.com Agents → sending reasoning request")
    resp = await client.post(settings.AGENTS_URL, headers=headers, json=payload)
    resp.raise_for_status()
    data = resp.json()

    # Express agent response includes output items; look for message.answer
    answer: str = ""
    for item in data.get("output", []):
        if item.get("type") == "message.answer":
            answer = item.get("text", "")
            break

    # Fallbacks for older schemas
    if not answer:
        answer = data.get("answer", "")
    if not answer and "choices" in data:
        choices = data["choices"]
        if choices:
            answer = choices[0].get("message", {}).get("content", "")

    return answer
