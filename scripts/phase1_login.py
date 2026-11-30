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

        if not is_login_page(info.current_url):
            print("STATUS: Already authenticated! Your saved browser session worked.")
            input("\nPress ENTER to close the browser window... ")
            return 0

        print("ACTION REQUIRED: LearnAfrica redirected you to the login page.")
        print("1. Switch to the open Microsoft Edge window.")
        print("2. Log in with your Email + Password (recommended if Google blocks automation).")
        print("3. Wait until your dashboard or lesson page fully loads.")
        print("4. Return here and press ENTER (or type 'q' then ENTER to quit).")

        while True:
            response = input("\nPress ENTER after you have logged in (or 'q' to quit): ").strip().lower()
            if response == "q":
                print("Exited without confirming login.")
                return 1

            # Check if login completed in another tab (e.g., OAuth popup/tab)
            browser.switch_to_authenticated_tab()

            # Always test navigating to the target lesson URL to verify cookies/session
            print("Checking session against your target lesson URL...")
            info = browser.goto(config.target_url)

            print("\n=== Session Check ===")
            print(f"Current URL       : {info.current_url}")
            print(f"Page title        : {info.page_title}")

            if not is_login_page(info.current_url):
                print("\nSTATUS: Logged in! Your session is now saved in .browser_profile/.")
                print("Verification tip: Run this script one more time to confirm you stay logged in.")
                input("\nPress ENTER to close the browser window... ")
                return 0

            print("\nStill redirected to login.")
            print("Open tabs detected:", browser.open_urls())
            print("Finish signing in inside the Edge window (Email + Password works most reliably),")
            print("then press ENTER again.")


if __name__ == "__main__":
    raise SystemExit(main())
