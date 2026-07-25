"""VFS Global appointment bot — orchestrates the booking flow.

Flow:
  1. Launch Chrome in remote debugging mode (or reuse a running instance).
  2. Attach Playwright over CDP and open the VFS login page.
  3. Fill in the email + password.
  4. PAUSE so the user can manually solve Cloudflare and enter the OTP.
  5. Start a new booking: select the centre/category, then fill applicant details.
"""

from __future__ import annotations

import sys

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, sync_playwright

from application_detail_filler import fill_application_details
from chrome import launch_chrome
from config import Config, get_config
from ws import get_ws_url
from your_details_filler import fill_your_details

LOGIN_TIMEOUT = 60_000


def _pause_for_manual_step(message: str) -> None:
    """Block until the user confirms a manual step is complete."""
    print("\n" + "=" * 70)
    print(message)
    print("=" * 70)
    input("Press Enter to continue once you are done... ")


def fill_login(page: Page, cfg: Config) -> None:
    """Fill the VFS login form with the configured credentials."""
    print("[bot] Navigating to login page:", cfg.base_url)
    page.goto(cfg.base_url, wait_until="domcontentloaded", timeout=LOGIN_TIMEOUT)

    email_selectors = [
        "input[formcontrolname='username']",
        "input[type='email']",
        "input[name='email']",
        "#email",
    ]
    password_selectors = [
        "input[formcontrolname='password']",
        "input[type='password']",
        "input[name='password']",
        "#password",
    ]

    _fill_first(page, email_selectors, cfg.vfs_email, "email")
    _fill_first(page, password_selectors, cfg.vfs_password, "password")
    print("[bot] Login form filled.")


def _fill_first(page: Page, selectors: list[str], value: str, label: str) -> None:
    for selector in selectors:
        locator = page.locator(selector)
        try:
            locator.first.wait_for(state="visible", timeout=3000)
            locator.first.fill(value)
            print(f"[bot] Filled {label} field ({selector}).")
            return
        except PlaywrightTimeoutError:
            continue
    print(f"[bot] WARNING: could not find the {label} field. Fill it manually.")


def start_new_booking(page: Page, cfg: Config) -> None:
    """Drive the post-login 'New Booking' flow."""
    print("[bot] Starting the New Booking flow...")
    button_clicked = False
    for label in ("Start New Booking", "New Booking", "Book Appointment", "Start"):
        button = page.get_by_role("button", name=label)
        try:
            button.first.wait_for(state="visible", timeout=3000)
            button.first.click()
            print(f"[bot] Clicked '{label}'.")
            button_clicked = True
            break
        except PlaywrightTimeoutError:
            continue

    if not button_clicked:
        print("[bot] WARNING: 'New Booking' button not found/clicked. Continuing anyway.")

    fill_application_details(page, cfg.center, cfg.category, cfg.sub_category)
    fill_your_details(page, cfg.applicant)
    print("[bot] Reached the end of the automated flow.")


def run() -> int:
    cfg = get_config()

    launch_chrome(cfg.chrome_user_data_dir, cfg.chrome_debug_port, cfg.chrome_path)
    ws_url = get_ws_url(cfg.chrome_debug_port)
    print("[bot] Chrome WebSocket URL:", ws_url)

    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(ws_url)
        context = browser.contexts[0] if browser.contexts else browser.new_context()
        page = context.pages[0] if context.pages else context.new_page()

        fill_login(page, cfg)

        _pause_for_manual_step(
            "Complete the Cloudflare challenge and submit the OTP in the browser.\n"
            "The bot will resume the booking flow afterwards."
        )

        start_new_booking(page, cfg)

        print("\n[bot] Done. Review the booking in the browser before confirming.")
        return 0


if __name__ == "__main__":
    sys.exit(run())
