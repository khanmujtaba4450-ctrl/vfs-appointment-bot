# VFS Global Appointment Bot

A Python bot that automates the VFS Global visa appointment system. It connects
to a real Chrome instance via Playwright (over the Chrome DevTools Protocol),
fills out the form fields, and completes the appointment steps.

## How It Works

Cloudflare and OTP verification are handled **manually**; the bot automatically
completes all remaining steps:

1. Opens Chrome in remote debugging mode.
2. Navigates to the VFS Global login page and fills in the email and password.
3. **Pauses** — you manually complete the Cloudflare + OTP verification.
4. Automatically completes the "New Booking" flow after login:
   - Selects the application centre and visa category.
   - Fills out the personal information ("Your Details") form.

Because real-world VFS portals differ slightly per country/mission and change
over time, the fillers are intentionally defensive: each field is matched using
several selector strategies, and a field that can't be found is skipped with a
log line rather than aborting the whole run. You should always review the
booking in the browser before confirming.

## Installation

### 1. Requirements

```bash
pip install -r requirements.txt
playwright install chromium
```

> A locally installed Google Chrome (or Chromium) is also required, since the
> bot drives a real browser so you can solve Cloudflare/OTP in a persistent
> profile.

### 2. Environment Variables

Copy and fill out the `.env.example` file:

```bash
cp .env.example .env
```

| Variable | Description |
| --- | --- |
| `VFS_EMAIL` | VFS account email |
| `VFS_PASSWORD` | VFS account password |
| `BASE_URL` | VFS country/mission login URL |
| `CENTER` | Visa application centre name (must match the dropdown label) |
| `CATEGORY` | Visa category (must match the dropdown label) |
| `SUB_CATEGORY` | Optional visa sub-category |
| `FIRST_NAME` … `EMAIL_ADDRESS` | Applicant information |
| `CHROME_USER_DATA_DIR` | Chrome profile directory |
| `CHROME_DEBUG_PORT` | Remote debugging port (default `9222`) |
| `CHROME_PATH` | Optional explicit path to the Chrome executable |

### 3. Running the Bot

```bash
python bot.py
```

The bot will launch Chrome, fill out the login form, and pause. Complete the
Cloudflare + OTP verification in the browser, then press **Enter** to let the
bot finish the booking flow.

## Project Structure

```
├── bot.py                       # Main bot — manages the flow
├── chrome.py                    # Starts Chrome in debug mode
├── ws.py                        # Fetches the Chrome WebSocket URL
├── config.py                    # Loads settings from .env
├── application_detail_filler.py # Centre/category selection
├── your_details_filler.py       # Personal information form
├── test_your_details.py         # Flow test script
├── .env.example                 # Environment variable template
└── requirements.txt
```

## Disclaimer

This project is for educational and personal automation purposes. Automating
interactions with VFS Global may be subject to their terms of service. You are
responsible for how you use it.
