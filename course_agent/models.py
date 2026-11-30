"""Shared data models for extracted lessons, quizzes, and safety classification."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

ResourceKind = Literal["pdf", "slide", "document", "video", "transcript", "link"]
QuestionType = Literal["single_choice", "multi_choice", "short_answer", "unknown"]
AssessmentCategory = Literal["none", "practice", "graded", "unknown"]


class ExtractedResource(BaseModel):
    """A downloadable document, slide deck, video, or transcript found on a lesson page."""

    title: str
    url: str
    kind: ResourceKind = "link"


class ExtractedQuestion(BaseModel):
    """A quiz question and its answer options extracted from the DOM."""

    index: int
    prompt: str
    question_type: QuestionType = "unknown"
    options: list[str] = Field(default_factory=list)


class QuizAssessmentInfo(BaseModel):
    """Fail-safe classification of whether a page contains a practice or graded quiz."""

    detected: bool = False
    category: AssessmentCategory = "none"
    signals: list[str] = Field(default_factory=list)
    allow_auto_interaction: bool = False


class NavigationLink(BaseModel):
    """A sidebar or next/previous lesson link found on the course page."""

    label: str
    url: str
    role: Literal["next", "previous", "lesson", "quiz", "other"] = "other"


class ExtractedLesson(BaseModel):
    """Structured snapshot of a single online course lesson or quiz page."""

    platform: str = "learnafrica"
    url: str
    course_id: str | None = None
    lesson_id: str | None = None
    page_title: str = ""
    lesson_title: str = ""
    headings: list[str] = Field(default_factory=list)
    lesson_text: str = ""
    resources: list[ExtractedResource] = Field(default_factory=list)
    quiz_info: QuizAssessmentInfo = Field(default_factory=QuizAssessmentInfo)
    questions: list[ExtractedQuestion] = Field(default_factory=list)
    navigation_links: list[NavigationLink] = Field(default_factory=list)
    dom_summary: dict[str, object] = Field(default_factory=dict)
    extracted_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
