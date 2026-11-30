"""Configuration loading for the course automation agent."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field

BrowserChannel = Literal["msedge", "chrome", "chromium"]

DEFAULT_TARGET_URL = (
    "https://learn-africa-five.vercel.app/learn/course/"
    "3af84dae-9a94-46dd-94cf-6279e64d3e6f/lesson/"
    "d27e725b-2e5e-4bc4-bbe8-394833cd1b45"
)


class AppConfig(BaseModel):
    """Runtime settings loaded from environment variables or defaults."""

    browser_channel: BrowserChannel = Field(
        default="msedge",
        description="Browser engine to launch: msedge, chrome, or chromium.",
    )
    browser_profile_dir: Path = Field(
        default=Path(".browser_profile"),
        description="Local directory for persistent authenticated browser session.",
    )
    target_url: str = Field(
        default=DEFAULT_TARGET_URL,
        description="Starting course or lesson URL.",
    )
    nav_timeout_ms: int = Field(
        default=30_000,
        ge=5_000,
        le=180_000,
        description="Default navigation timeout in milliseconds.",
    )
    headless: bool = Field(
        default=False,
        description="Keep False so you can see the browser and log in manually.",
    )


def load_config(env_file: Path | None = None) -> AppConfig:
    """Load configuration from `.env` (if present) and environment variables."""
    if env_file is not None:
        load_dotenv(dotenv_path=env_file, override=False)
    else:
        load_dotenv(override=False)

    raw_channel = os.getenv("BROWSER_CHANNEL", "msedge").strip().lower()
    if raw_channel not in ("msedge", "chrome", "chromium"):
        raw_channel = "msedge"

    profile_dir = Path(os.getenv("BROWSER_PROFILE_DIR", ".browser_profile"))
    target_url = os.getenv("TARGET_URL", DEFAULT_TARGET_URL).strip() or DEFAULT_TARGET_URL

    raw_timeout = os.getenv("NAV_TIMEOUT_MS", "30000").strip()
    try:
        nav_timeout_ms = int(raw_timeout)
    except ValueError:
        nav_timeout_ms = 30_000

    return AppConfig(
        browser_channel=raw_channel,  # type: ignore[arg-type]
        browser_profile_dir=profile_dir,
        target_url=target_url,
        nav_timeout_ms=nav_timeout_ms,
        headless=False,
    )
