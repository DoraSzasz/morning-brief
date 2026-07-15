"""Preview the email format without sending anything.

Runs the real structured brief on the mock calendar, renders the HTML email,
and writes it to brief_preview.html so you can open it in a browser. Needs only
ANTHROPIC_API_KEY (no Resend, no calendars).

  python3 preview_email.py
  open brief_preview.html      # macOS
"""

from datetime import date

from morning_brief import build_brief_json, render_email_html
from try_mock import mock_calendar

if __name__ == "__main__":
    label = date.today().strftime("%A, %B %-d")
    data = build_brief_json(mock_calendar, label)
    html = render_email_html(data, label, is_tomorrow=False)
    with open("brief_preview.html", "w") as f:
        f.write(html)
    print("Wrote brief_preview.html — open it in a browser to see the format.")
