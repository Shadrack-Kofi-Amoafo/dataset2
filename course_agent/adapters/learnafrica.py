"""Read-only LearnAfrica site adapter.

Extracts lesson notes, downloadable documents/slides/transcripts, quiz questions,
navigation links, and fail-safe practice-vs-graded signals without clicking submit
or modifying page state.
"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from playwright.sync_api import Page

from course_agent.adapters.base import SiteAdapter
from course_agent.models import (
    ExtractedLesson,
    ExtractedQuestion,
    ExtractedResource,
    NavigationLink,
    QuestionType,
    QuizAssessmentInfo,
    ResourceKind,
)

LEARNAFRICA_LESSON_RE = re.compile(
    r"/learn/course/(?P<course_id>[^/?#]+)/lesson/(?P<lesson_id>[^/?#]+)",
    re.IGNORECASE,
)

GRADED_KEYWORDS = (
    "graded",
    "final exam",
    "midterm",
    "certification",
    "certificate exam",
    "proctored",
    "honor code",
    "honour code",
    "timed exam",
    "formal assessment",
    "graded assessment",
    "graded quiz",
    "pass mark",
    "counts toward your grade",
)

PRACTICE_KEYWORDS = (
    "practice quiz",
    "practice exercise",
    "knowledge check",
    "quick check",
    "check your understanding",
    "self-check",
    "self check",
    "ungraded",
    "review quiz",
    "lesson quiz",
    "practice questions",
)


def parse_learnafrica_ids(url: str) -> tuple[str | None, str | None]:
    """Extract (course_id, lesson_id) from a LearnAfrica lesson URL."""
    match = LEARNAFRICA_LESSON_RE.search(url)
    if not match:
        return None, None
    return match.group("course_id"), match.group("lesson_id")


def classify_resource_kind(url: str, label: str = "") -> ResourceKind:
    """Classify a resource URL/label into pdf, slide, document, video, transcript, or link."""
    combined = f"{url} {label}".lower()
    if "transcript" in combined or "captions" in combined or url.lower().endswith((".vtt", ".srt")):
        return "transcript"
    if url.lower().endswith(".pdf") or "pdf" in label.lower():
        return "pdf"
    if any(ext in combined for ext in (".ppt", ".pptx", "slides", "presentation")):
        return "slide"
    if any(ext in combined for ext in (".doc", ".docx", ".txt", ".md", "handout", "worksheet")):
        return "document"
    if any(ext in combined for ext in (".mp4", ".webm", "youtube.com", "youtu.be", "vimeo.com", "video")):
        return "video"
    return "link"


def classify_assessment(
    url: str,
    page_text: str,
    headings: list[str],
    question_count: int,
) -> QuizAssessmentInfo:
    """Fail-safe assessment classifier.

    Rule:
    - Any graded/exam/certification signal -> `graded`, `allow_auto_interaction=False`.
    - Positive practice signal + zero graded signals -> `practice`, `allow_auto_interaction=True`
      (still subject to explicit human approval in Phase 4).
    - Questions detected without clear practice signal -> `unknown`, `allow_auto_interaction=False`.
    - No quiz signals and zero questions -> `none`.
    """
    haystack = "\n".join([url, *headings, page_text]).lower()
    graded_hits = [kw for kw in GRADED_KEYWORDS if kw in haystack]
    practice_hits = [kw for kw in PRACTICE_KEYWORDS if kw in haystack]
    generic_quiz_signal = (
        question_count > 0
        or "quiz" in url.lower()
        or any("quiz" in h.lower() or "question" in h.lower() for h in headings)
    )

    if graded_hits:
        return QuizAssessmentInfo(
            detected=True,
            category="graded",
            signals=[f"graded:{kw}" for kw in graded_hits]
            + [f"practice:{kw}" for kw in practice_hits],
            allow_auto_interaction=False,
        )

    if practice_hits:
        return QuizAssessmentInfo(
            detected=True,
            category="practice",
            signals=[f"practice:{kw}" for kw in practice_hits],
            allow_auto_interaction=True,
        )

    if generic_quiz_signal:
        return QuizAssessmentInfo(
            detected=True,
            category="unknown",
            signals=["generic:quiz_or_questions_detected_without_practice_label"],
            allow_auto_interaction=False,
        )

    return QuizAssessmentInfo(
        detected=False,
        category="none",
        signals=[],
        allow_auto_interaction=False,
    )


def _clean_text(value: str) -> str:
    """Normalize whitespace while preserving paragraph breaks."""
    lines = [line.strip() for line in value.splitlines()]
    cleaned_lines: list[str] = []
    previous_blank = False
    for line in lines:
        if not line:
            if not previous_blank and cleaned_lines:
                cleaned_lines.append("")
            previous_blank = True
        else:
            cleaned_lines.append(line)
            previous_blank = False
    return "\n".join(cleaned_lines).strip()


# JavaScript snippet executed read-only inside the page to gather structured DOM data.
_DOM_EXTRACTION_JS = r"""
() => {
  const isVisible = (el) => {
    if (!el) return false;
    const style = window.getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') {
      return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  };

  const clean = (s) => (s || '').replace(/\s+/g, ' ').trim();

  // Pick the primary content container (main/article preferred over whole body)
  const mainContainer =
    document.querySelector('main') ||
    document.querySelector('article') ||
    document.querySelector('[role="main"]') ||
    document.body;

  const headings = Array.from(mainContainer.querySelectorAll('h1, h2, h3, h4'))
    .filter(isVisible)
    .map((h) => clean(h.innerText))
    .filter(Boolean);

  const lessonTitle =
    headings[0] ||
    clean((document.querySelector('h1') || {}).innerText) ||
    clean(document.title);

  // Extract readable text from main content area
  const rawMainText = mainContainer ? (mainContainer.innerText || '') : '';

  // Collect links/resources (PDFs, slides, videos, transcripts, downloadable files)
  const resources = [];
  const seenRes = new Set();
  const addResource = (title, url, hint) => {
    if (!url) return;
    const key = url;
    if (seenRes.has(key)) return;
    seenRes.add(key);
    resources.push({ title: clean(title) || url, url, hint: hint || '' });
  };

  for (const a of Array.from(document.querySelectorAll('a[href]'))) {
    const href = a.getAttribute('href') || '';
    const text = clean(a.innerText || a.getAttribute('aria-label') || '');
    const lower = (href + ' ' + text).toLowerCase();
    if (
      /\.(pdf|ppt|pptx|doc|docx|txt|md|vtt|srt|mp4|webm)(\?|$)/i.test(href) ||
      lower.includes('download') ||
      lower.includes('transcript') ||
      lower.includes('slides') ||
      lower.includes('handout')
    ) {
      addResource(text, a.href, 'anchor');
    }
  }

  for (const video of Array.from(document.querySelectorAll('video'))) {
    const src = video.currentSrc || video.getAttribute('src') || '';
    if (src) addResource('Lesson Video', src, 'video');
    for (const track of Array.from(video.querySelectorAll('track'))) {
      const tsrc = track.getAttribute('src') || '';
      if (tsrc) {
        addResource(track.getAttribute('label') || 'Video Transcript', track.src || tsrc, 'transcript');
      }
    }
  }

  for (const iframe of Array.from(document.querySelectorAll('iframe[src]'))) {
    const src = iframe.getAttribute('src') || '';
    if (/(youtube|youtu\.be|vimeo|loom|drive\.google|slides|pdf)/i.test(src)) {
      addResource(iframe.getAttribute('title') || 'Embedded Media', src, 'iframe');
    }
  }

  // Extract quiz questions from fieldsets, radiogroups, or structured quiz cards
  const questions = [];
  const seenPrompts = new Set();

  const labelForInput = (input) => {
    if (input.id) {
      const lbl = document.querySelector(`label[for="${CSS.escape(input.id)}"]`);
      if (lbl) return clean(lbl.innerText);
    }
    const parentLabel = input.closest('label');
    if (parentLabel) return clean(parentLabel.innerText);
    const parent = input.parentElement;
    if (parent) return clean(parent.innerText);
    return clean(input.value || '');
  };

  // Strategy 1: Group radio/checkbox inputs by `name` or closest container
  const inputs = Array.from(
    mainContainer.querySelectorAll('input[type="radio"], input[type="checkbox"]')
  ).filter((el) => {
    const style = window.getComputedStyle(el);
    return style.display !== 'none' || (el.closest('label') && isVisible(el.closest('label')));
  });

  const groups = new Map();
  inputs.forEach((inp, idx) => {
    const groupKey =
      inp.name ||
      (inp.closest('fieldset, [role="radiogroup"], [role="group"], section, article, form')
        ? 'container_' +
          Array.from(
            document.querySelectorAll('fieldset, [role="radiogroup"], [role="group"], section, article, form')
          ).indexOf(inp.closest('fieldset, [role="radiogroup"], [role="group"], section, article, form'))
        : 'ungrouped_' + idx);
    if (!groups.has(groupKey)) groups.set(groupKey, []);
    groups.get(groupKey).push(inp);
  });

  for (const [, groupInputs] of groups.entries()) {
    if (groupInputs.length < 2) continue;
    const container =
      groupInputs[0].closest('fieldset, [role="radiogroup"], [role="group"], section, article, li, div.card, div') ||
      mainContainer;
    const options = groupInputs.map(labelForInput).filter(Boolean);
    const optionSet = new Set(options);

    // Find prompt text inside the container excluding option labels
    let prompt = '';
    const legend = container.querySelector('legend, h2, h3, h4, p');
    if (legend && !optionSet.has(clean(legend.innerText))) {
      prompt = clean(legend.innerText);
    }
    if (!prompt) {
      const lines = (container.innerText || '')
        .split('\n')
        .map(clean)
        .filter((l) => l && !optionSet.has(l));
      prompt = lines[0] || 'Question';
    }

    if (prompt && options.length >= 2 && !seenPrompts.has(prompt)) {
      seenPrompts.add(prompt);
      const qType = groupInputs[0].type === 'checkbox' ? 'multi_choice' : 'single_choice';
      questions.push({ prompt, question_type: qType, options });
    }
  }

  // Strategy 2: Button-based quiz options (common in React/Next.js quiz components)
  if (questions.length === 0) {
    const candidateBlocks = Array.from(
      mainContainer.querySelectorAll('section, article, form, [role="radiogroup"], div')
    ).filter((el) => {
      if (!isVisible(el)) return false;
      const directButtons = Array.from(el.querySelectorAll(':scope > button, :scope > div > button')).filter(
        (b) => {
          const t = clean(b.innerText);
          if (!t || t.length > 260) return false;
          const lower = t.toLowerCase();
          return !['next', 'previous', 'back', 'submit', 'check', 'continue', 'complete', 'mark complete'].includes(lower);
        }
      );
      return directButtons.length >= 2 && directButtons.length <= 6;
    });

    for (const block of candidateBlocks) {
      const optionButtons = Array.from(block.querySelectorAll(':scope > button, :scope > div > button')).filter(
        (b) => {
          const t = clean(b.innerText);
          const lower = t.toLowerCase();
          return (
            t &&
            t.length <= 260 &&
            !['next', 'previous', 'back', 'submit', 'check', 'continue', 'complete', 'mark complete'].includes(lower)
          );
        }
      );
      const options = optionButtons.map((b) => clean(b.innerText)).filter(Boolean);
      const optionSet = new Set(options);
      const headingOrP = block.querySelector('h2, h3, h4, p, [class*="question"]');
      let prompt = headingOrP ? clean(headingOrP.innerText) : '';
      if (!prompt || optionSet.has(prompt)) {
        const lines = (block.innerText || '')
          .split('\n')
          .map(clean)
          .filter((l) => l && !optionSet.has(l));
        prompt = lines[0] || '';
      }
      // Require question-like prompt to avoid grabbing generic tab bars
      if (
        prompt &&
        options.length >= 2 &&
        (prompt.includes('?') || prompt.length >= 20) &&
        !seenPrompts.has(prompt)
      ) {
        seenPrompts.add(prompt);
        questions.push({ prompt, question_type: 'single_choice', options });
      }
    }
  }

  // Collect lesson/quiz/next/previous navigation links
  const navLinks = [];
  const seenNav = new Set();
  for (const a of Array.from(document.querySelectorAll('a[href]'))) {
    if (!isVisible(a)) continue;
    const label = clean(a.innerText || a.getAttribute('aria-label') || '');
    const href = a.href || '';
    if (!label || !href || seenNav.has(href + '|' + label)) continue;
    const lower = (label + ' ' + href).toLowerCase();
    let role = null;
    if (lower.includes('next')) role = 'next';
    else if (lower.includes('prev') || lower.includes('previous')) role = 'previous';
    else if (lower.includes('quiz') || lower.includes('assessment')) role = 'quiz';
    else if (href.includes('/lesson/')) role = 'lesson';
    if (role) {
      seenNav.add(href + '|' + label);
      navLinks.push({ label, url: href, role });
    }
  }

  // Visible tabs/buttons summary to help tune platform selectors if needed
  const visibleButtons = Array.from(document.querySelectorAll('button, [role="tab"]'))
    .filter(isVisible)
    .map((b) => clean(b.innerText || b.getAttribute('aria-label') || ''))
    .filter((t) => t && t.length <= 80)
    .slice(0, 40);

  return {
    pageTitle: clean(document.title),
    lessonTitle,
    headings: headings.slice(0, 40),
    rawMainText,
    resources,
    questions,
    navLinks: navLinks.slice(0, 60),
    domSummary: {
      hasMainTag: Boolean(document.querySelector('main')),
      hasArticleTag: Boolean(document.querySelector('article')),
      radioCount: document.querySelectorAll('input[type="radio"]').length,
      checkboxCount: document.querySelectorAll('input[type="checkbox"]').length,
      videoCount: document.querySelectorAll('video').length,
      iframeCount: document.querySelectorAll('iframe').length,
      visibleButtons,
    },
  };
}
"""


class LearnAfricaAdapter(SiteAdapter):
    """Read-only adapter for https://learn-africa-five.vercel.app/."""

    platform_name = "learnafrica"

    def can_handle(self, url: str) -> bool:
        host = urlparse(url).netloc.lower()
        return "learn-africa" in host or "/learn/course/" in url.lower()

    def extract_current_page(self, page: Page) -> ExtractedLesson:
        """Read the currently open page without clicking or mutating state."""
        current_url = page.url
        course_id, lesson_id = parse_learnafrica_ids(current_url)

        raw: dict[str, object] = page.evaluate(_DOM_EXTRACTION_JS)

        headings = [str(h) for h in (raw.get("headings") or [])]  # type: ignore[union-attr]
        lesson_text = _clean_text(str(raw.get("rawMainText") or ""))

        resources: list[ExtractedResource] = []
        for item in raw.get("resources") or []:  # type: ignore[union-attr]
            res_url = urljoin(current_url, str(item.get("url") or ""))
            title = str(item.get("title") or res_url)
            hint = str(item.get("hint") or "")
            kind = classify_resource_kind(res_url, f"{title} {hint}")
            resources.append(ExtractedResource(title=title, url=res_url, kind=kind))

        questions: list[ExtractedQuestion] = []
        for idx, q in enumerate(raw.get("questions") or [], start=1):  # type: ignore[union-attr]
            q_type_raw = str(q.get("question_type") or "unknown")
            q_type: QuestionType = (
                q_type_raw
                if q_type_raw in ("single_choice", "multi_choice", "short_answer", "unknown")
                else "unknown"
            )  # type: ignore[assignment]
            questions.append(
                ExtractedQuestion(
                    index=idx,
                    prompt=str(q.get("prompt") or "").strip(),
                    question_type=q_type,
                    options=[str(o).strip() for o in (q.get("options") or []) if str(o).strip()],
                )
            )

        nav_links: list[NavigationLink] = []
        for link in raw.get("navLinks") or []:  # type: ignore[union-attr]
            role = str(link.get("role") or "other")
            if role not in ("next", "previous", "lesson", "quiz", "other"):
                role = "other"
            nav_links.append(
                NavigationLink(
                    label=str(link.get("label") or ""),
                    url=urljoin(current_url, str(link.get("url") or "")),
                    role=role,  # type: ignore[arg-type]
                )
            )

        quiz_info = classify_assessment(
            url=current_url,
            page_text=lesson_text,
            headings=headings,
            question_count=len(questions),
        )

        return ExtractedLesson(
            platform=self.platform_name,
            url=current_url,
            course_id=course_id,
            lesson_id=lesson_id,
            page_title=str(raw.get("pageTitle") or ""),
            lesson_title=str(raw.get("lessonTitle") or ""),
            headings=headings,
            lesson_text=lesson_text,
            resources=resources,
            quiz_info=quiz_info,
            questions=questions,
            navigation_links=nav_links,
            dom_summary=dict(raw.get("domSummary") or {}),  # type: ignore[arg-type]
        )
