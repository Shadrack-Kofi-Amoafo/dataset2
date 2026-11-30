"""Base interface for learning-platform site adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod

from playwright.sync_api import Page

from course_agent.models import ExtractedLesson


class SiteAdapter(ABC):
    """Abstract adapter so additional learning platforms can be added cleanly."""

    platform_name: str = "generic"

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """Return True if this adapter matches the given URL."""

    @abstractmethod
    def extract_current_page(self, page: Page) -> ExtractedLesson:
        """Extract lesson notes, resources, quiz questions, and navigation links (read-only)."""
