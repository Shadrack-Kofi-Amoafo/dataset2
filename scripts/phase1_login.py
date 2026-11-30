"""Phase 1 Verification Script: Persistent Browser Login for LearnAfrica.

Run this script to:
1. Launch a real browser with a persistent local profile (`.browser_profile/`).
2. Open your LearnAfrica lesson URL.
3. Let you log in manually if needed (no passwords are ever stored by this tool).
4. Confirm your authenticated session is preserved when you re-run the script.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly as `python scripts/phase1_login.py`
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from course_agent.browser import PersistentBrowserManager, is_login_page
from course_agent.config import load_config


def main() -> int:
    config = load_config()
    print("=== Phase 1: Persistent Browser Session ===")
    print(f"Preferred browser : {config.browser_channel}")
    print(f"Profile directory : {config.browser_profile_dir.resolve()}")
    print(f"Target URL        : {config.target_url}")
    print()

    with PersistentBrowserManager(config) as browser:
        info = browser.goto(config.target_url)
        print(f"Browser launched  : {info.channel_used}")
        print(f"Current URL       : {info.current_url}")
        print(f"Page title        : {info.page_title}")
        print()

        if is_login_page(info.current_url):
            print("ACTION REQUIRED: LearnAfrica redirected you to the login page.")
            print("1. Log into LearnAfrica manually in the open browser window.")
            print("2. Wait until your course/lesson page loads.")
            print("3. Come back here and press ENTER to confirm your session.")
            input("\nPress ENTER after you have logged in... ")

            # Navigate back to target URL if login landed on dashboard/home
            if is_login_page(browser.page.url):
                print("\nWarning: It looks like the browser is still on a login page.")
                print(f"Current URL: {browser.page.url}")
                return 1

            if config.target_url not in browser.page.url:
                print("Navigating to your target lesson URL...")
                info = browser.goto(config.target_url)
            else:
                info = browser.goto(browser.page.url)

            print("\n=== Session Check After Login ===")
            print(f"Current URL       : {info.current_url}")
            print(f"Page title        : {info.page_title}")
            if is_login_page(info.current_url):
                print("STATUS: Still redirected to login. Please retry logging in.")
                return 1
            print("STATUS: Logged in! Your session is now saved in .browser_profile/.")
            print("Close check: Run this script a second time to verify you stay logged in.")
        else:
            print("STATUS: Already authenticated! Your saved browser session worked.")
            input("\nPress ENTER to close the browser window... ")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
