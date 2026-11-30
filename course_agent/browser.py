"""Persistent Playwright browser session manager.

Handles launching a real browser with a local persistent profile so the user
can log in manually without storing passwords in code or plain text.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from playwright.sync_api import BrowserContext, Page, Playwright, sync_playwright

from course_agent.config import AppConfig, BrowserChannel


@dataclass
class BrowserSessionInfo:
    """Metadata describing the active browser session."""

    channel_used: str
    profile_dir: Path
    current_url: str
    page_title: str


def build_channel_fallback_order(preferred: BrowserChannel) -> list[str | None]:
    """Return Playwright launch channels to try in order.

    `None` instructs Playwright to use its bundled Chromium binary.
    """
    order: list[str | None] = []
    candidates: Iterable[str | None] = (
        None if preferred == "chromium" else preferred,
        "msedge",
        "chrome",
        None,
    )
    for item in candidates:
        if item not in order:
            order.append(item)
    return order


def is_login_page(url: str) -> bool:
    """Heuristically detect whether the browser was redirected to a login screen."""
    lowered = url.lower()
    login_markers = ("/login", "/signin", "/sign-in", "/auth/login", "accounts.google.com")
    return any(marker in lowered for marker in login_markers)


def select_authenticated_url(urls: Iterable[str]) -> str | None:
    """Return the first non-blank, non-login URL from open browser tabs, if any."""
    for url in urls:
        cleaned = url.strip()
        if not cleaned or cleaned.startswith(("about:", "chrome:", "edge:")):
            continue
        if not is_login_page(cleaned):
            return cleaned
    return None


class PersistentBrowserManager:
    """Context manager for a Playwright persistent browser session."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._playwright: Playwright | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None
        self.channel_used: str = "unknown"

    def start(self) -> Page:
        """Launch the browser using a persistent local profile directory."""
        profile_dir = self.config.browser_profile_dir.resolve()
        profile_dir.mkdir(parents=True, exist_ok=True)

        self._playwright = sync_playwright().start()
        errors: list[str] = []

        for channel in build_channel_fallback_order(self.config.browser_channel):
            launch_kwargs: dict[str, object] = {
                "user_data_dir": str(profile_dir),
                "headless": self.config.headless,
                "viewport": {"width": 1280, "height": 860},
                # Reduce automation flags that sometimes interfere with normal login flows
                "args": ["--disable-blink-features=AutomationControlled"],
            }
            if channel is not None:
                launch_kwargs["channel"] = channel

            try:
                self._context = self._playwright.chromium.launch_persistent_context(
                    **launch_kwargs  # type: ignore[arg-type]
                )
                self.channel_used = channel or "chromium"
                break
            except Exception as exc:  # pragma: no cover - platform dependent
                label = channel or "chromium"
                errors.append(f"{label}: {exc}")

        if self._context is None:
            self.close()
            joined = "\n  - ".join(errors)
            raise RuntimeError(
                "Could not launch any browser channel.\n"
                f"Tried:\n  - {joined}\n\n"
                "Fix: make sure Microsoft Edge or Chrome is installed, or run "
                "`python -m playwright install chromium`."
            )

        self._context.set_default_timeout(self.config.nav_timeout_ms)
        self._context.set_default_navigation_timeout(self.config.nav_timeout_ms)

        self._page = (
            self._context.pages[0] if self._context.pages else self._context.new_page()
        )
        return self._page

    @property
    def page(self) -> Page:
        """Return the active browser page, recovering if the original tab closed."""
        if self._context is None:
            raise RuntimeError("Browser session has not been started yet.")
        open_pages = [p for p in self._context.pages if not p.is_closed()]
        if self._page is None or self._page.is_closed():
            self._page = open_pages[0] if open_pages else self._context.new_page()
        return self._page

    def switch_to_authenticated_tab(self) -> Page:
        """Prefer an open non-login tab (helpful when OAuth opens a new tab)."""
        if self._context is None:
            raise RuntimeError("Browser session has not been started yet.")
        open_pages = [p for p in self._context.pages if not p.is_closed()]
        for candidate in open_pages:
            if select_authenticated_url([candidate.url]) is not None:
                self._page = candidate
                return candidate
        return self.page

    def open_urls(self) -> list[str]:
        """List URLs of all currently open tabs in the browser context."""
        if self._context is None:
            return []
        return [p.url for p in self._context.pages if not p.is_closed()]

    def goto(self, url: str) -> BrowserSessionInfo:
        """Navigate to a URL and return current session metadata."""
        page = self.page
        page.goto(url, wait_until="domcontentloaded")
        # Give JS-rendered SPAs a brief moment to settle redirects (e.g., auth redirect)
        try:
            page.wait_for_load_state("networkidle", timeout=8_000)
        except Exception:
            # Some apps keep background connections open; domcontentloaded is still valid
            pass
        return BrowserSessionInfo(
            channel_used=self.channel_used,
            profile_dir=self.config.browser_profile_dir.resolve(),
            current_url=page.url,
            page_title=page.title(),
        )

    def close(self) -> None:
        """Cleanly close the browser context and Playwright runtime."""
        if self._context is not None:
            try:
                self._context.close()
            finally:
                self._context = None
                self._page = None
        if self._playwright is not None:
            try:
                self._playwright.stop()
            finally:
                self._playwright = None

    def __enter__(self) -> PersistentBrowserManager:
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
