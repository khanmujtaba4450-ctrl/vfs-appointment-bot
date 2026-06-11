"""Fills the 'Your Details' (applicant personal information) form.

The VFS applicant form is an Angular Material form. Text inputs are matched by
their ``formcontrolname`` / label, while dropdowns (gender, nationality) are
``mat-select`` overlays. Each helper is defensive: a field that cannot be found
is skipped with a log line rather than aborting the whole flow, because the exact
set of fields differs between missions.
"""

from __future__ import annotations

from config import Applicant
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

DEFAULT_TIMEOUT = 30_000


def _fill_text(page: Page, names: list[str], value: str) -> bool:
    """Fill the first matching text input from a list of candidate names/labels."""
    if not value:
        return False
    for name in names:
        locators = [
            page.locator(f"input[formcontrolname='{name}']"),
            page.locator(f"input[name='{name}']"),
            page.get_by_label(name, exact=False),
            page.get_by_placeholder(name),
        ]
        for locator in locators:
            try:
                if locator.count() > 0:
                    field = locator.first
                    field.wait_for(state="visible", timeout=5_000)
                    field.fill(value)
                    print(f"[details] Filled '{name}'.")
                    return True
            except PlaywrightTimeoutError:
                continue
    print(f"[details] Could not find a field for: {names}")
    return False


def _select_dropdown(page: Page, label: str, value: str) -> bool:
    """Choose ``value`` from a ``mat-select`` dropdown identified by ``label``."""
    if not value:
        return False
    triggers = [
        page.get_by_role("combobox", name=label),
        page.locator(f"mat-select[formcontrolname='{label.lower()}']"),
        page.locator(
            "mat-form-field",
            has=page.locator(f"mat-label:has-text('{label}')"),
        ).locator("mat-select"),
    ]
    for candidate in triggers:
        try:
            if candidate.count() > 0:
                candidate.first.click()
                option = (
                    page.locator("mat-option, [role='option']")
                    .filter(has_text=value)
                    .first
                )
                option.wait_for(state="visible", timeout=DEFAULT_TIMEOUT)
                option.click()
                print(f"[details] Selected '{value}' for '{label}'.")
                return True
        except PlaywrightTimeoutError:
            continue
    print(f"[details] Could not find dropdown for: {label}")
    return False


def fill_your_details(page: Page, applicant: Applicant) -> None:
    """Populate the applicant personal information form."""
    print("[details] Filling applicant personal information...")

    _fill_text(page, ["firstName", "FirstName", "First Name", "Given Name"], applicant.first_name)
    _fill_text(page, ["lastName", "LastName", "Last Name", "Surname"], applicant.last_name)
    _fill_text(page, ["dateOfBirth", "DateOfBirth", "Date of Birth"], applicant.date_of_birth)
    _fill_text(
        page,
        ["passportNumber", "PassportNumber", "Passport Number"],
        applicant.passport_number,
    )
    _fill_text(
        page,
        ["passportExpiryDate", "PassportExpiry", "Passport Expiry"],
        applicant.passport_expiry,
    )
    _fill_text(page, ["contactNumber", "phoneNumber", "Mobile Number", "Phone"], applicant.phone_number)
    _fill_text(page, ["email", "emailAddress", "Email", "Email Address"], applicant.email_address)

    _select_dropdown(page, "Gender", applicant.gender)
    _select_dropdown(page, "Nationality", applicant.nationality)

    # Submit / continue to the next step.
    for label in ("Continue", "Save", "Save and Continue", "Submit", "Next"):
        button = page.get_by_role("button", name=label)
        try:
            if button.count() > 0 and button.first.is_enabled():
                button.first.click()
                print(f"[details] Clicked '{label}'.")
                return
        except PlaywrightTimeoutError:
            continue
    print("[details] No continue button clicked; verify the form manually.")
