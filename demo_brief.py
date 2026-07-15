"""Demo runner for the Live. Points ONLY at a throwaway demo calendar.

Uses a made-up Google calendar (ICAL_URL_DEMO) and safe, made-up rules
(demo_rules.txt), so nothing personal is ever on screen. Real keys and real
calendars are never touched.

Setup (once, before the Live):
  1. Create a throwaway Google account + calendar. Add the fake events from
     demo_calendar_events.md for today and tomorrow.
  2. Get its Secret address in iCal format -> ICAL_URL_DEMO.
  3. To send email, sign up for a Resend account with the DEMO inbox address
     (so onboarding@resend.dev is allowed to deliver to it) -> RESEND_API_KEY,
     and set BRIEF_TO_EMAIL to that same demo address.

Run (or use ./demo_run.sh, which exports the env for you):
  python3 demo_brief.py             # today's brief, printed to the terminal
  python3 demo_brief.py tomorrow    # tomorrow's brief, printed
  python3 demo_brief.py today email # render the HTML email to demo_preview.html
  python3 demo_brief.py today send  # actually email the brief to BRIEF_TO_EMAIL
"""

import os
import sys
from datetime import date, timedelta

# Force safe, made-up rules for the demo. Never load your personal rules file.
os.environ["BRIEF_RULES_FILE"] = "demo_rules.txt"

from morning_brief import (  # noqa: E402  (import after setting the env var)
    build_brief,
    build_brief_json,
    fetch_ical,
    render_email_html,
    send_email,
)

if __name__ == "__main__":
    args = sys.argv[1:]
    is_tomorrow = "tomorrow" in args
    target = date.today() + timedelta(days=1) if is_tomorrow else date.today()
    label = target.strftime("%A, %B %-d")

    calendar = fetch_ical(os.environ["ICAL_URL_DEMO"], "Demo calendar", target)

    if "send" in args:
        data = build_brief_json(calendar, label)
        html = render_email_html(data, label, is_tomorrow)
        subject = f"{'Tomorrow' if is_tomorrow else 'Today'}'s brief: {label}"
        send_email(subject, html)
        print(f"Sent demo brief for {label} to {os.environ['BRIEF_TO_EMAIL']}")
    elif "email" in args:
        data = build_brief_json(calendar, label)
        html = render_email_html(data, label, is_tomorrow)
        with open("demo_preview.html", "w") as f:
            f.write(html)
        print("Wrote demo_preview.html. Open it to show the email format.")
    else:
        print(build_brief(calendar, today=label))
