"""Phase 2 Script: Read-Only LearnAfrica Lesson Notes & Quiz Extractor.

Uses your saved `.browser_profile/` session to:
1. Open your LearnAfrica lesson (no re-login required once Phase 1 passed).
2. Let you navigate to any lesson or quiz page in Edge if you wish.
3. Extract lesson text, downloadable resources, quiz questions, and safety labels.
4. Save clean `.md` and `.json` files inside `extracted/` (gitignored).
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from course_agent.adapters.learnafrica import LearnAfricaAdapter
from course_agent.browser import PersistentBrowserManager, is_login_page
from course_agent.config import load_config
from course_agent.exporter import save_extracted_lesson


def main() -> int:
    config = load_config()
    adapter = LearnAfricaAdapter()

    print("=== Phase 2: Read-Only Lesson & Quiz Extractor ===")
    print(f"Profile directory : {config.browser_profile_dir.resolve()}")
    print(f"Starting URL      : {config.target_url}")
    print()

    with PersistentBrowserManager(config) as browser:
        info = browser.goto(config.target_url)
        print(f"Opened ({info.channel_used}): {info.current_url}")

        if is_login_page(info.current_url):
            print("\nSession needs login. Please sign in inside the Edge window first,")
            print("navigate to your lesson, then press ENTER here.")
            input("Press ENTER once your lesson is loaded... ")
            browser.switch_to_authenticated_tab()

        while True:
            print("\n--- Ready to Extract (Read-Only) ---")
            print("Tip: In Edge, you can stay on this lesson OR click any Quiz / Next Lesson tab.")
            cmd = input("Press ENTER to extract the current page (or type 'q' to quit): ").strip().lower()
            if cmd == "q":
                print("Done! Your extracted files are saved in the `extracted/` folder.")
                return 0

            page = browser.switch_to_authenticated_tab()
            lesson = adapter.extract_current_page(page)
            md_path, json_path = save_extracted_lesson(lesson)

            print("\n=== Extraction Summary ===")
            print(f"Lesson title      : {lesson.lesson_title}")
            print(f"Current URL       : {lesson.url}")
            print(f"Text length       : {len(lesson.lesson_text)} characters")
            print(f"Resources found   : {len(lesson.resources)}")
            print(f"Quiz status       : {lesson.quiz_info.category} (detected={lesson.quiz_info.detected})")
            print(f"Questions found   : {len(lesson.questions)}")
            print(f"Visible buttons   : {lesson.dom_summary.get('visibleButtons', [])[:12]}")
            print(f"Saved Markdown    : {md_path.resolve()}")
            print(f"Saved JSON        : {json_path.resolve()}")

            if lesson.questions:
                print("\nPreview of extracted questions:")
                for q in lesson.questions[:5]:
                    print(f"  Q{q.index}: {q.prompt} ({len(q.options)} options)")
            else:
                print("\nNo quiz questions detected on this view.")
                print("If the quiz is on another tab/button (like 'Quiz' or 'Practice'),")
                print("click it in Edge and press ENTER again to extract the questions!")


if __name__ == "__main__":
    raise SystemExit(main())
