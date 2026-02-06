"""
Configuration module — loads secrets and app settings from environment variables.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Centralised settings pulled from .env or system environment."""

    # You.com API credentials
    YDC_API_KEY: str = os.getenv("YDC_API_KEY", "")
    YOU_API_KEY: str = os.getenv("YOU_API_KEY", "")  # Bearer token for Agents API

    # You.com API endpoints
    SEARCH_URL: str = "https://api.ydc-index.io/v1/search"
    CONTENTS_URL: str = "https://api.ydc-index.io/v1/contents"
    AGENTS_URL: str = "https://api.you.com/v1/agents/runs"

    # Tuning knobs
    MAX_SEARCH_RESULTS: int = 5
    MAX_CONTENT_URLS: int = 3
    REQUEST_TIMEOUT: float = 30.0

    def validate(self) -> None:
        missing = []
        if not self.YDC_API_KEY:
            missing.append("YDC_API_KEY")
        if not self.YOU_API_KEY:
            missing.append("YOU_API_KEY")
        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}"
            )


settings = Settings()
