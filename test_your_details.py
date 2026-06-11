"""Standalone flow test for the 'Your Details' filler.

This script attaches to an already-running, already-logged-in Chrome session
(via the remote debugging port) and runs only the applicant details step. It is
handy for iterating on selectors without going through login + OTP each time.

Usage:
    1. Start Chrome and log in manually (or run `python chrome.py`).
    2. Navigate to the 'Your Details' page of a booking.
    3. Run: python test_your_details.py
"""

from __future__ import annotations

import sys

from playwright.sync_api import sync_playwright

from config import get_config
from ws import get_ws_url
from your_details_filler import fill_your_details


def main() -> int:
    cfg = get_config()
    ws_url = get_ws_url(cfg.chrome_debug_port)
    print("[test] Connecting to:", ws_url)

    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(ws_url)
        if not browser.contexts or not browser.contexts[0].pages:
            print("[test] No open page found. Open the 'Your Details' page first.")
            return 1
        page = browser.contexts[0].pages[0]
        print("[test] Active page:", page.url)
        fill_your_details(page, cfg.applicant)
        print("[test] Filler finished. Inspect the form in the browser.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
