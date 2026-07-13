"""
STEP 2 - The actual monitor. Run this around midnight (see scheduling notes at bottom).

Install deps (if not already done):
    pip install playwright --break-system-packages
    playwright install chromium

WHAT THIS DOES
--------------
1. Loads the booking page in a headless browser (needed because the calendar
   is JS-rendered, not plain HTML).
2. Looks for dates that are NOT marked "sbarrato" (full) - i.e. open ones.
3. If it finds any, emails you immediately and stops.
4. If nothing's open yet, waits a bit and checks again, for up to MAX_MINUTES.

>>> IMPORTANT: the CSS selectors in `find_open_dates()` are PLACEHOLDERS. <<<
Run step1_debug_dump.py first, look at calendar_debug.png / .html, and tell me
what the actual day cells and "full" indicator look like - I'll fill these in
for real. Right now this script will run but won't correctly detect
availability until that's done.
"""

import os
import time
import smtplib
from email.mime.text import MIMEText
from playwright.sync_api import sync_playwright

# ---------------- CONFIG ----------------
URL = "https://www.bobalchimiaspicchi.com/prenota2.php"
PARTY_SIZE = 2  # how many people - adjust if the site needs this selected first

CHECK_INTERVAL_SECONDS = 20   # how often to re-check
MAX_MINUTES = 15              # give up after this long (new dates unlock at midnight,
                               # so 10-15 min after midnight is normally plenty)

# Credentials come from environment variables (set as GitHub Actions secrets -
# see the setup guide). Never hardcode passwords in this file.
EMAIL_FROM = os.environ["EMAIL_FROM"]
EMAIL_TO = os.environ["EMAIL_TO"]
EMAIL_APP_PASSWORD = os.environ["EMAIL_APP_PASSWORD"]
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
# -----------------------------------------


def send_email(subject: str, body: str):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = EMAIL_TO
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(EMAIL_FROM, EMAIL_APP_PASSWORD)
        server.send_message(msg)
    print(f"Email sent: {subject}")


def find_open_dates(page) -> list[str]:
    """
    Returns a list of date labels that appear open (not "sbarrato"/full).

    PLACEHOLDER LOGIC - replace once we know the real markup from step 1.
    Typical pattern for this kind of calendar widget: each day is a <td> or
    <div> with a class like "day" plus an extra class like "full" or
    "sbarrato" when it's unavailable. Example of what the real version
    might look like:

        cells = page.query_selector_all(".calendar .day:not(.sbarrato)")
        return [c.inner_text().strip() for c in cells if c.inner_text().strip()]
    """
    # --- TEMP: just returns nothing until real selectors are added ---
    return []


def check_once() -> list[str]:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(URL, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(1500)

        # TODO: if the site requires selecting party size / room type before
        # the calendar shows real availability, do that here, e.g.:
        # page.select_option("select#persone", str(PARTY_SIZE))
        # page.wait_for_timeout(1000)

        open_dates = find_open_dates(page)
        browser.close()
        return open_dates


def main():
    deadline = time.time() + MAX_MINUTES * 60
    print("Monitoring started...")

    while time.time() < deadline:
        try:
            open_dates = check_once()
        except Exception as e:
            print(f"Check failed: {e}")
            open_dates = []

        if open_dates:
            send_email(
                "Table available at Bob Alchimia!",
                f"Open date(s) found: {', '.join(open_dates)}\n\nBook now: {URL}",
            )
            print("Done - email sent.")
            return

        print(f"No availability yet, checking again in {CHECK_INTERVAL_SECONDS}s...")
        time.sleep(CHECK_INTERVAL_SECONDS)

    print("Gave up after MAX_MINUTES with nothing found.")


if __name__ == "__main__":
    main()
