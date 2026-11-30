"""Offline unit tests for Phase 2 extraction, safety classification, and Markdown export."""

from pathlib import Path

from course_agent.adapters.learnafrica import (
    LearnAfricaAdapter,
    classify_assessment,
    classify_resource_kind,
    parse_learnafrica_ids,
)
from course_agent.exporter import render_lesson_markdown, save_extracted_lesson, slugify_filename
from course_agent.models import (
    ExtractedLesson,
    ExtractedQuestion,
    ExtractedResource,
    QuizAssessmentInfo,
)


def test_parse_learnafrica_ids():
    url = (
        "https://learn-africa-five.vercel.app/learn/course/"
        "3af84dae-9a94-46dd-94cf-6279e64d3e6f/lesson/"
        "d27e725b-2e5e-4bc4-bbe8-394833cd1b45"
    )
    course_id, lesson_id = parse_learnafrica_ids(url)
    assert course_id == "3af84dae-9a94-46dd-94cf-6279e64d3e6f"
    assert lesson_id == "d27e725b-2e5e-4bc4-bbe8-394833cd1b45"


def test_classify_resource_kind():
    assert classify_resource_kind("https://example.com/notes.pdf") == "pdf"
    assert classify_resource_kind("https://example.com/captions.vtt") == "transcript"
    assert classify_resource_kind("https://example.com/deck.pptx") == "slide"
    assert classify_resource_kind("https://youtu.be/abc123") == "video"


def test_classify_assessment_fail_safe():
    # Practice quiz with zero graded signals
    practice = classify_assessment(
        url="https://learn-africa-five.vercel.app/learn/course/1/lesson/2",
        page_text="Complete this practice quiz to check your understanding.",
        headings=["Practice Quiz"],
        question_count=3,
    )
    assert practice.detected is True
    assert practice.category == "practice"
    assert practice.allow_auto_interaction is True

    # Mixed graded + practice signals MUST fail safe to graded/read-only
    graded = classify_assessment(
        url="https://learn-africa-five.vercel.app/learn/course/1/lesson/3",
        page_text="This is a graded quiz and certification exam. Practice before starting.",
        headings=["Final Exam"],
        question_count=10,
    )
    assert graded.detected is True
    assert graded.category == "graded"
    assert graded.allow_auto_interaction is False

    # Questions with no practice label MUST fail safe to unknown/read-only
    unknown = classify_assessment(
        url="https://learn-africa-five.vercel.app/learn/course/1/lesson/4",
        page_text="Answer the following questions.",
        headings=["Module Questions"],
        question_count=2,
    )
    assert unknown.detected is True
    assert unknown.category == "unknown"
    assert unknown.allow_auto_interaction is False


def test_learnafrica_adapter_can_handle():
    adapter = LearnAfricaAdapter()
    assert adapter.can_handle("https://learn-africa-five.vercel.app/learn/course/a/lesson/b") is True
    assert adapter.can_handle("https://example.org/about") is False


def test_markdown_export_and_save(tmp_path: Path):
    lesson = ExtractedLesson(
        url="https://learn-africa-five.vercel.app/learn/course/c1/lesson/d27e725b-2e5e",
        course_id="c1",
        lesson_id="d27e725b-2e5e",
        lesson_title="Ethical Duties of IT Workers and Users",
        lesson_text="Least privilege limits system permissions to the minimum needed.",
        resources=[
            ExtractedResource(
                title="Slides",
                url="https://example.com/slides.pdf",
                kind="pdf",
            )
        ],
        quiz_info=QuizAssessmentInfo(
            detected=True,
            category="practice",
            signals=["practice:practice quiz"],
            allow_auto_interaction=True,
        ),
        questions=[
            ExtractedQuestion(
                index=1,
                prompt="What does least privilege mean?",
                question_type="single_choice",
                options=[
                    "Giving everyone admin access",
                    "Giving only the minimum access needed for assigned tasks",
                ],
            )
        ],
    )

    md = render_lesson_markdown(lesson)
    assert "# Ethical Duties of IT Workers and Users" in md
    assert "### Q1. What does least privilege mean?" in md
    assert "**B.** Giving only the minimum access needed for assigned tasks" in md

    md_path, json_path = save_extracted_lesson(lesson, output_dir=tmp_path)
    assert md_path.exists()
    assert json_path.exists()
    assert "d27e725b" in md_path.name
    assert slugify_filename("Ethical Duties: IT & Users!") == "ethical-duties-it-users"
