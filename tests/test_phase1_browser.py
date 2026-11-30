"""Offline unit tests for Phase 1 configuration and browser session helpers."""

from pathlib import Path

from course_agent.browser import (
    build_channel_fallback_order,
    is_login_page,
    select_authenticated_url,
)
from course_agent.config import AppConfig, load_config


def test_channel_fallback_order_msedge():
    assert build_channel_fallback_order("msedge") == ["msedge", "chrome", None]


def test_channel_fallback_order_chrome():
    assert build_channel_fallback_order("chrome") == ["chrome", "msedge", None]


def test_channel_fallback_order_chromium():
    assert build_channel_fallback_order("chromium") == [None, "msedge", "chrome"]


def test_is_login_page_detection():
    assert is_login_page("https://learn-africa-five.vercel.app/login") is True
    assert is_login_page("https://accounts.google.com/o/oauth2/auth") is True
    assert (
        is_login_page(
            "https://learn-africa-five.vercel.app/learn/course/abc/lesson/123"
        )
        is False
    )


def test_select_authenticated_url():
    assert (
        select_authenticated_url(
            [
                "https://learn-africa-five.vercel.app/login",
                "https://learn-africa-five.vercel.app/learn/course/abc/lesson/123",
            ]
        )
        == "https://learn-africa-five.vercel.app/learn/course/abc/lesson/123"
    )
    assert select_authenticated_url(["about:blank", "https://learn-africa-five.vercel.app/login"]) is None


def test_load_config_defaults(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("BROWSER_CHANNEL", raising=False)
    monkeypatch.delenv("BROWSER_PROFILE_DIR", raising=False)
    monkeypatch.delenv("TARGET_URL", raising=False)
    monkeypatch.delenv("NAV_TIMEOUT_MS", raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "BROWSER_CHANNEL=chrome\nBROWSER_PROFILE_DIR=.custom_profile\nNAV_TIMEOUT_MS=45000\n",
        encoding="utf-8",
    )
    cfg = load_config(env_file=env_file)
    assert isinstance(cfg, AppConfig)
    assert cfg.browser_channel == "chrome"
    assert cfg.browser_profile_dir == Path(".custom_profile")
    assert cfg.nav_timeout_ms == 45000
    assert cfg.headless is False
