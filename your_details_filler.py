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
                first_loc = locator.first
                first_loc.wait_for(state="visible", timeout=1000)
                first_loc.fill(value)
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
        page.locator(f"mat-select[formcontrolname='{label.replace(' ', '').lower()}']"),
        page.locator(
            "mat-form-field",
            has=page.locator(f"mat-label:has-text('{label}')"),
        ).locator("mat-select"),
    ]
    for candidate in triggers:
        try:
            first_loc = candidate.first
            first_loc.wait_for(state="visible", timeout=1000)
            first_loc.click()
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

    # Wait up to 15s for the form elements to load
    try:
        page.locator("input[formcontrolname], input[name], mat-select").first.wait_for(state="visible", timeout=15000)
    except PlaywrightTimeoutError:
        print("[details] Warning: Form elements did not load within 15 seconds.")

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

    # Fill phone code/dial code
    if applicant.phone_code:
        print("[details] Filling phone code:", applicant.phone_code)
        if not _select_dropdown(page, "Phone Code", applicant.phone_code):
            if not _select_dropdown(page, "Dial Code", applicant.phone_code):
                if not _select_dropdown(page, "Country Code", applicant.phone_code):
                    _fill_text(page, ["dialCode", "DialCode", "PhoneCode", "phoneCode", "dial_code"], applicant.phone_code)

    _fill_text(page, ["contactNumber", "phoneNumber", "Mobile Number", "Phone"], applicant.phone_number)
    _fill_text(page, ["email", "emailAddress", "Email", "Email Address"], applicant.email_address)

    _select_dropdown(page, "Gender", applicant.gender)
    _select_dropdown(page, "Nationality", applicant.nationality)

    # Submit / continue to the next step.
    for label in ("Continue", "Save", "Save and Continue", "Submit", "Next"):
        button = page.get_by_role("button", name=label)
        try:
            button.first.wait_for(state="visible", timeout=3000)
            button.first.click(timeout=5000)
            print(f"[details] Clicked '{label}'.")
            return
        except PlaywrightTimeoutError:
            continue
    print("[details] No continue button clicked; verify the form manually.")
