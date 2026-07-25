"""Fills the 'Application Details' step of the VFS new-booking flow.

This step selects the Visa Application Centre, the visa category and (when
present) the sub-category. VFS portals are Angular apps that render their
dropdowns as Material ``mat-select`` components, so we open the overlay panel
and click the option whose text matches the configured value.
"""

from __future__ import annotations

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

DEFAULT_TIMEOUT = 30_000


def _select_mat_option(page: Page, select_label: str, option_text: str) -> bool:
    """Open a ``mat-select`` identified by nearby label text and choose an option.

    Returns ``True`` if an option was clicked, ``False`` if the control could not
    be found (e.g. the sub-category dropdown is absent for some missions).
    """
    if not option_text:
        return False

    # Try a few strategies to locate the trigger for this dropdown.
    triggers = [
        page.get_by_role("combobox", name=select_label),
        page.locator(f"mat-select[aria-label='{select_label}']"),
        page.locator(
            "mat-form-field",
            has=page.locator(f"mat-label:has-text('{select_label}')"),
        ).locator("mat-select"),
    ]

    trigger = None
    for candidate in triggers:
        try:
            first_loc = candidate.first
            first_loc.wait_for(state="visible", timeout=3000)
            trigger = first_loc
            break
        except PlaywrightTimeoutError:
            continue

    if trigger is None:
        return False

    trigger.click()

    # Material renders options into an overlay appended to the body.
    option = page.locator("mat-option, [role='option']").filter(has_text=option_text).first
    option.wait_for(state="visible", timeout=DEFAULT_TIMEOUT)
    option.click()
    return True


def fill_application_details(page: Page, center: str, category: str, sub_category: str = "") -> None:
    """Complete the Application Details step.

    Parameters mirror the values configured in ``.env``: the application centre,
    visa category and optional sub-category.
    """
    # Wait for the main page elements or visa centers to appear
    print("[application] Waiting for page/dropdowns to load...")
    try:
        # We can wait for a general select or form field to be visible first
        page.locator("mat-select").first.wait_for(state="visible", timeout=15000)
    except PlaywrightTimeoutError:
        print("[application] Warning: No mat-select became visible within 15s.")

    print("[application] Selecting Visa Application Centre:", center)
    if not _select_mat_option(page, "Visa Application Centre", center):
        # Fall back to the more generic label some portals use.
        _select_mat_option(page, "Application Centre", center)

    print("[application] Selecting visa category:", category)
    if not _select_mat_option(page, "Category", category):
        _select_mat_option(page, "Visa Category", category)

    if sub_category:
        print("[application] Selecting sub-category:", sub_category)
        if not _select_mat_option(page, "Sub Category", sub_category):
            _select_mat_option(page, "Sub-Category", sub_category)

    # Advance to the next step. The continue button label varies slightly.
    for label in ("Continue", "Next", "Save and Continue"):
        button = page.get_by_role("button", name=label)
        try:
            button.first.wait_for(state="visible", timeout=3000)
            button.first.click(timeout=5000)  # Wait for it to be actionable/enabled
            print(f"[application] Clicked '{label}'.")
            return
        except PlaywrightTimeoutError:
            continue
    print("[application] No continue button clicked; verify the step manually.")
