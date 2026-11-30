"""Export extracted lesson notes and quiz questions to Markdown and JSON."""

from __future__ import annotations

import json
import re
from pathlib import Path

from course_agent.models import ExtractedLesson


def slugify_filename(text: str, fallback: str = "lesson") -> str:
    """Create a Windows-safe lowercase filename slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return (cleaned[:60] or fallback)


def render_lesson_markdown(lesson: ExtractedLesson) -> str:
    """Render an ExtractedLesson into a clean study-ready Markdown document."""
    lines: list[str] = []
    title = lesson.lesson_title or lesson.page_title or "Untitled Lesson"
    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"- **Platform:** {lesson.platform}")
    lines.append(f"- **URL:** {lesson.url}")
    if lesson.course_id:
        lines.append(f"- **Course ID:** `{lesson.course_id}`")
    if lesson.lesson_id:
        lines.append(f"- **Lesson ID:** `{lesson.lesson_id}`")
    lines.append(f"- **Extracted at:** {lesson.extracted_at}")
    lines.append(
        f"- **Quiz status:** `{lesson.quiz_info.category}` "
        f"(detected={lesson.quiz_info.detected}, auto_interaction_allowed={lesson.quiz_info.allow_auto_interaction})"
    )
    if lesson.quiz_info.signals:
        lines.append(f"- **Quiz signals:** {', '.join(lesson.quiz_info.signals)}")
    lines.append("")

    if lesson.resources:
        lines.append("## Resources & Media")
        lines.append("")
        for res in lesson.resources:
            lines.append(f"- [{res.kind}] [{res.title}]({res.url})")
        lines.append("")

    if lesson.questions:
        lines.append("## Extracted Quiz Questions")
        lines.append("")
        if lesson.quiz_info.category == "graded":
            lines.append(
                "> **SAFETY NOTICE:** This page looks like a **graded or certification assessment**. "
                "Read-only study assistance only — do not auto-submit."
            )
            lines.append("")
        for q in lesson.questions:
            lines.append(f"### Q{q.index}. {q.prompt}")
            lines.append(f"*Type: {q.question_type}*")
            lines.append("")
            for opt_idx, option in enumerate(q.options):
                letter = chr(ord("A") + opt_idx) if opt_idx < 26 else str(opt_idx + 1)
                lines.append(f"- **{letter}.** {option}")
            lines.append("")

    lines.append("## Lesson Notes / Page Text")
    lines.append("")
    lines.append(lesson.lesson_text or "_No lesson text extracted._")
    lines.append("")

    if lesson.navigation_links:
        lines.append("## Detected Navigation Links")
        lines.append("")
        for nav in lesson.navigation_links[:25]:
            lines.append(f"- `{nav.role}`: {nav.label} — {nav.url}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def save_extracted_lesson(
    lesson: ExtractedLesson,
    output_dir: Path = Path("extracted"),
) -> tuple[Path, Path]:
    """Save both Markdown (.md) and structured JSON (.json) files for a lesson."""
    output_dir.mkdir(parents=True, exist_ok=True)
    base_name = slugify_filename(
        lesson.lesson_title or lesson.lesson_id or "lesson",
        fallback="lesson",
    )
    if lesson.lesson_id:
        short_id = lesson.lesson_id[:8]
        if short_id not in base_name:
            base_name = f"{base_name}-{short_id}"

    md_path = output_dir / f"{base_name}.md"
    json_path = output_dir / f"{base_name}.json"

    md_path.write_text(render_lesson_markdown(lesson), encoding="utf-8")
    json_path.write_text(
        json.dumps(lesson.model_dump(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return md_path, json_path
