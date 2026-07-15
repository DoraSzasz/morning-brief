"""The Morning Brief — one model call turns a raw calendar into a one-page brief.

The engine never touches Google or Outlook. The fetchers never touch the model.
One function gathers data, one exercises judgment. Swap either side freely.

Run it:  python3 morning_brief.py
"""

import json
import os
from datetime import date, datetime, timedelta

from anthropic import Anthropic

client = Anthropic()  # reads ANTHROPIC_API_KEY from your environment


# ── The engine ───────────────────────────────────────────────────────────────
# One model call, one structured prompt, one clean output. The lesson is in the
# prompt: it tells the model to act like a chief of staff who cuts things, not a
# summarizer who lists them.

def _extra_rules():
    """Personal, private rules loaded from a gitignored file, so names and
    addresses never live in the shared code. Returns '' if the file is absent,
    which keeps the committed code generic and safe to show on a shared screen.
    Set BRIEF_RULES_FILE to point elsewhere (the demo uses safe, made-up rules)."""
    path = os.environ.get("BRIEF_RULES_FILE", "brief_rules.local.txt")
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read().strip()
    except FileNotFoundError:
        return ""
    return ("\n" + text) if text else ""


def build_brief(calendar, today="today"):
    extra = _extra_rules()
    prompt = f"""You are the chief of staff to a busy senior leader.
Below is their raw calendar for {today} as JSON.

Write a one-page morning brief. Be dense. No filler.

Structure it exactly like this:
1. THE THREE THAT MATTER: the 3 events that genuinely need their attention.
   For each: one line on why, one line on what to walk in knowing.
2. DECISIONS DUE TODAY: any decision the calendar implies must be made today.
   Include the deadline and who is waiting on it.
3. CUT LIST: events they can skip, decline, or send a delegate to.

Rules:
- A 1:1, a legal or contract sync, and anything with a decision in the notes
  outranks a standup or a vendor pitch.
- If a note says someone wants a commitment today, that is a DECISION DUE.
- Do not invent anything that is not in the calendar.
- No em-dashes. Short sentences.
- Events come from multiple calendars, each tagged with a source. If two events
  from different sources overlap in time, flag it as a CONFLICT at the top.
{extra}
CALENDAR:
{json.dumps(calendar, indent=2)}
"""
    resp = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text


# ── The engine, structured ───────────────────────────────────────────────────
# Same judgment, but the model returns typed fields instead of prose so we can
# render a clean HTML email. Structured outputs guarantee the shape.

BRIEF_SCHEMA = {
    "type": "object",
    "properties": {
        "conflicts": {
            "type": "array",
            "items": {"type": "string"},
        },
        "three_that_matter": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "time": {"type": "string"},
                    "title": {"type": "string"},
                    "why": {"type": "string"},
                    "walk_in_knowing": {"type": "string"},
                },
                "required": ["time", "title", "why", "walk_in_knowing"],
                "additionalProperties": False,
            },
        },
        "decisions_due": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "decision": {"type": "string"},
                    "deadline": {"type": "string"},
                    "waiting_on": {"type": "string"},
                },
                "required": ["decision", "deadline", "waiting_on"],
                "additionalProperties": False,
            },
        },
        "cut_list": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "action": {"type": "string"},
                },
                "required": ["title", "action"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["conflicts", "three_that_matter", "decisions_due", "cut_list"],
    "additionalProperties": False,
}


def _strip_dashes(obj):
    """Belt and suspenders: replace any em/en dash the model still slips in."""
    if isinstance(obj, str):
        return obj.replace("—", ", ").replace("–", "-")
    if isinstance(obj, list):
        return [_strip_dashes(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _strip_dashes(v) for k, v in obj.items()}
    return obj


def build_brief_json(calendar, day_label="today"):
    extra = _extra_rules()
    prompt = f"""You are the chief of staff to a busy senior leader.
Below is their raw calendar for {day_label} as JSON.

Produce a dense, one-page brief as structured data. No filler. Fill these fields:
- three_that_matter: the 3 events that genuinely need their attention. For each:
  time ("HH:MM" or "all-day"), title, why (one line), walk_in_knowing (one line).
- decisions_due: any decision the calendar implies must be made on this day. For
  each: decision, deadline, waiting_on (who is waiting on it).
- cut_list: events they can skip, decline, or delegate. For each: title, action
  (one of: skip, decline, send a delegate).
- conflicts: if two events from different sources overlap in time, one short
  string each describing the clash. Empty list if none.

Rules:
- A 1:1, a legal or contract sync, and anything with a decision in the notes
  outranks a standup or a vendor pitch.
- If a note says someone wants a commitment on this day, that is a decision due.
- Do not invent anything that is not in the calendar.
- Short sentences. No em-dashes.
{extra}
CALENDAR:
{json.dumps(calendar, indent=2)}
"""
    resp = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=1500,
        output_config={"format": {"type": "json_schema", "schema": BRIEF_SCHEMA}},
        messages=[{"role": "user", "content": prompt}],
    )
    text = next(b.text for b in resp.content if b.type == "text")
    return _strip_dashes(json.loads(text))


# ── Email rendering + sending ────────────────────────────────────────────────
# A clean HTML template with inline CSS (email clients ignore <style> blocks).

def render_email_html(data, day_label, is_tomorrow):
    from html import escape

    accent = "#4338ca"
    ink = "#1f2937"
    muted = "#6b7280"

    def section_label(text):
        return (f'<div style="font-size:12px;font-weight:700;letter-spacing:.08em;'
                f'text-transform:uppercase;color:{accent};margin:28px 0 12px;">'
                f'{escape(text)}</div>')

    blocks = []

    # Conflicts banner (only if any)
    conflicts = data.get("conflicts") or []
    if conflicts:
        items = "".join(
            f'<div style="margin:4px 0;">{escape(c)}</div>' for c in conflicts)
        blocks.append(
            f'<div style="background:#fef2f2;border:1px solid #fecaca;'
            f'border-radius:10px;padding:14px 16px;color:#991b1b;font-size:14px;'
            f'margin-bottom:8px;"><strong>Conflicts</strong>{items}</div>')

    # The three that matter
    blocks.append(section_label("The three that matter"))
    for i, e in enumerate(data.get("three_that_matter", []), 1):
        blocks.append(
            f'<div style="margin:0 0 16px;padding:14px 16px;background:#f9fafb;'
            f'border:1px solid #eef0f2;border-radius:10px;">'
            f'<div style="font-size:15px;color:{ink};">'
            f'<span style="display:inline-block;min-width:22px;height:22px;'
            f'line-height:22px;text-align:center;background:{accent};color:#fff;'
            f'border-radius:11px;font-size:12px;font-weight:700;margin-right:8px;">'
            f'{i}</span>'
            f'<span style="color:{muted};font-variant-numeric:tabular-nums;">'
            f'{escape(e.get("time",""))}</span>&nbsp;&nbsp;'
            f'<strong>{escape(e.get("title",""))}</strong></div>'
            f'<div style="font-size:14px;color:{ink};margin:8px 0 0 30px;">'
            f'{escape(e.get("why",""))}</div>'
            f'<div style="font-size:13px;color:{muted};margin:4px 0 0 30px;">'
            f'Walk in knowing: {escape(e.get("walk_in_knowing",""))}</div></div>')

    # Decisions due
    decisions = data.get("decisions_due") or []
    blocks.append(section_label(
        "Decisions due " + ("tomorrow" if is_tomorrow else "today")))
    if decisions:
        for d in decisions:
            blocks.append(
                f'<div style="margin:0 0 12px;padding-left:12px;'
                f'border-left:3px solid {accent};">'
                f'<div style="font-size:14px;color:{ink};font-weight:600;">'
                f'{escape(d.get("decision",""))}</div>'
                f'<div style="font-size:13px;color:{muted};margin-top:2px;">'
                f'Deadline: {escape(d.get("deadline","-"))} &nbsp;|&nbsp; '
                f'Waiting on: {escape(d.get("waiting_on","-"))}</div></div>')
    else:
        blocks.append(f'<div style="font-size:14px;color:{muted};">None.</div>')

    # Cut list
    cut = data.get("cut_list") or []
    blocks.append(section_label("Cut list"))
    if cut:
        rows = "".join(
            f'<li style="margin:6px 0;font-size:14px;color:{ink};">'
            f'{escape(c.get("title",""))} '
            f'<span style="color:{muted};">({escape(c.get("action",""))})</span>'
            f'</li>' for c in cut)
        blocks.append(f'<ul style="margin:0;padding-left:20px;">{rows}</ul>')
    else:
        blocks.append(f'<div style="font-size:14px;color:{muted};">Nothing to cut.</div>')

    eyebrow = "Tomorrow's brief" if is_tomorrow else "Morning brief"
    body = "".join(blocks)

    return f"""<!doctype html>
<html><body style="margin:0;padding:0;background:#f4f5f7;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"
       style="background:#f4f5f7;padding:24px 0;">
  <tr><td align="center">
    <table role="presentation" width="600" cellpadding="0" cellspacing="0"
           style="max-width:600px;width:100%;background:#ffffff;border:1px solid #e6e8eb;
                  border-radius:14px;overflow:hidden;
                  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
      <tr><td style="padding:28px 28px 8px;">
        <div style="font-size:12px;font-weight:700;letter-spacing:.1em;
                    text-transform:uppercase;color:{accent};">{escape(eyebrow)}</div>
        <div style="font-size:24px;font-weight:800;color:{ink};margin-top:4px;">
          {escape(day_label)}</div>
      </td></tr>
      <tr><td style="padding:0 28px 28px;">{body}</td></tr>
      <tr><td style="padding:16px 28px;border-top:1px solid #eef0f2;
                     font-size:12px;color:{muted};">
        Generated by The Morning Brief. Read with your coffee.
      </td></tr>
    </table>
  </td></tr>
</table>
</body></html>"""


def send_email(subject, html):
    """Send the brief via Resend. No Gmail app password needed.

    Sign up at resend.com, create an API key, and set:
      RESEND_API_KEY   your Resend key
      BRIEF_TO_EMAIL   where to send the brief (your inbox)
      BRIEF_FROM_EMAIL optional; defaults to Resend's onboarding sender, which
                       can only email the address that owns the Resend account.
                       Set a verified-domain sender to send elsewhere.
    """
    import requests

    # "Display Name <address>": the name is what shows in the inbox.
    from_name = os.environ.get("BRIEF_FROM_NAME", "Dora's Morning E-mails Brief")
    from_addr = os.environ.get("BRIEF_FROM_EMAIL", "onboarding@resend.dev")

    resp = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}",
                 "Content-Type": "application/json"},
        json={
            "from": f"{from_name} <{from_addr}>",
            "to": [os.environ["BRIEF_TO_EMAIL"]],
            "subject": subject,
            "html": html,
        },
        timeout=30,
    )
    if resp.status_code >= 300:
        raise RuntimeError(f"Email send failed: {resp.status_code} {resp.text}")
    return resp.json()


# ── The fetchers ─────────────────────────────────────────────────────────────
# Every source, however different its API, gets translated into the same handful
# of keys before it goes near the engine: start, title, attendees, notes, source.

def fetch_ical(ics_url, source_label, day=None):
    """Fetch one calendar's events for a given day from its secret iCal URL.

    `day` is a datetime.date; defaults to today. Pass tomorrow for an evening
    "brief for tomorrow" run.

    Works for any standard ICS feed:
    - Google: Settings -> Settings for my calendars -> [calendar] -> Secret
      address in iCal format.
    - Outlook / Microsoft 365: Settings -> Calendar -> Shared calendars ->
      Publish a calendar -> "Can view all details" -> copy the ICS link.

    It is a plain HTTPS GET of a bearer-token URL. No OAuth, no login, so it
    works even when a Google account is in the Advanced Protection Program, and
    needs no Azure app registration for Outlook. Treat the URL like a password:
    anyone with it can read the calendar. Keep it in an env var, never in code.
    """
    import requests
    import recurring_ical_events
    from icalendar import Calendar

    # Outlook often hands out a webcal:// link; it's just http-over-the-wire.
    if ics_url.startswith("webcal://"):
        ics_url = "https://" + ics_url[len("webcal://"):]

    ics_text = requests.get(ics_url, timeout=30).text
    if "BEGIN:VCALENDAR" not in ics_text[:200].upper():
        raise ValueError(
            f"{source_label}: the URL did not return an iCal feed (got a web "
            f"page instead). Check that this is the 'Secret address in iCal "
            f"format' and ends in /basic.ics. Starts with: {ics_text[:80]!r}"
        )
    cal = Calendar.from_ical(ics_text)

    # The target day's window, in local time. Recurring events are expanded
    # into their concrete occurrences for that day.
    day = day or date.today()
    occurrences = recurring_ical_events.of(cal).between(day, day + timedelta(days=1))

    calendar = []
    for e in occurrences:
        dtstart = e.get("DTSTART").dt
        if isinstance(dtstart, datetime):
            start = dtstart.astimezone().strftime("%H:%M")  # -> local HH:MM
        else:
            start = "all-day"

        attendees = e.get("ATTENDEE", [])
        if not isinstance(attendees, list):
            attendees = [attendees]

        calendar.append({
            "start": start,
            "title": str(e.get("SUMMARY", "(no title)")),
            "attendees": [str(a).replace("mailto:", "") for a in attendees],
            "notes": str(e.get("DESCRIPTION", "")),
            "source": source_label,
        })
    return calendar


def fetch_google_calendar(token_file, source_label, day=None):
    """Fetch one Google account's events for a given day (default today). Read-only."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials.from_authorized_user_file(token_file)
    service = build("calendar", "v3", credentials=creds)

    day = day or datetime.utcnow().date()
    base = datetime(day.year, day.month, day.day)
    start = base.isoformat() + "Z"
    end = (base + timedelta(days=1)).isoformat() + "Z"

    events = service.events().list(
        calendarId="primary", timeMin=start, timeMax=end,
        singleEvents=True, orderBy="startTime",
    ).execute().get("items", [])

    calendar = []
    for e in events:
        start_dt = e["start"].get("dateTime", e["start"].get("date"))
        calendar.append({
            "start": start_dt[11:16] if "T" in start_dt else "all-day",
            "title": e.get("summary", "(no title)"),
            "attendees": [a.get("email", "") for a in e.get("attendees", [])],
            "notes": e.get("description", ""),
            "source": source_label,
        })
    return calendar


def fetch_outlook_calendar(client_id, tenant_id, source_label="Outlook (work)", day=None):
    """Fetch one Outlook account's events for a given day (default today)."""
    import msal
    import requests

    app = msal.PublicClientApplication(
        client_id, authority=f"https://login.microsoftonline.com/{tenant_id}")
    flow = app.initiate_device_flow(scopes=["Calendars.Read"])
    print(flow["message"])  # approve the code in a browser, once
    token = app.acquire_token_by_device_flow(flow)["access_token"]

    day = day or datetime.utcnow().date()
    base = datetime(day.year, day.month, day.day)
    start = base.isoformat() + "Z"
    end = (base + timedelta(days=1)).isoformat() + "Z"

    url = "https://graph.microsoft.com/v1.0/me/calendarview"
    params = {"startDateTime": start, "endDateTime": end,
              "$orderby": "start/dateTime"}
    items = requests.get(url, headers={"Authorization": f"Bearer {token}"},
                         params=params).json().get("value", [])

    calendar = []
    for e in items:
        calendar.append({
            "start": e["start"]["dateTime"][11:16],
            "title": e.get("subject", "(no title)"),
            "attendees": [a["emailAddress"]["address"]
                          for a in e.get("attendees", [])],
            "notes": e.get("bodyPreview", ""),
            "source": source_label,
        })
    return calendar


def fetch_all_calendars(day=None):
    """Merge every calendar you own into one sorted day.

    Add or remove a line per account. The secret iCal URL is the default path
    because it works even under Google's Advanced Protection Program. The OAuth
    and Outlook fetchers are left commented as alternatives (see the README).
    """
    events = []

    # Secret iCal URLs, read from env vars so they never live in the code.
    # The same fetcher handles Google and Outlook — both are standard ICS feeds.
    # Each Google *calendar* has its own secret address, so a second calendar
    # (like coaching) is just another line.
    events += fetch_ical(os.environ["ICAL_URL_PERSONAL"], "Gmail (personal)", day)
    events += fetch_ical(os.environ["ICAL_URL_WORK"], "Outlook (work)", day)
    events += fetch_ical(os.environ["ICAL_URL_COACHING"], "Google (coaching)", day)

    # Alternatives (need OAuth / an Azure app registration):
    # events += fetch_google_calendar("token_work.json", "Gmail (work)", day)
    # events += fetch_outlook_calendar(client_id="YOUR_CLIENT_ID",
    #                                  tenant_id="YOUR_TENANT_ID", day=day)

    events.sort(key=lambda e: e["start"] if e["start"] != "all-day" else "00:00")
    return events


# ── Put it together ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    # `python3 morning_brief.py`           -> today   (morning run)
    # `python3 morning_brief.py tomorrow`  -> tomorrow (evening run)
    is_tomorrow = len(sys.argv) > 1 and sys.argv[1] == "tomorrow"
    target = date.today() + timedelta(days=1) if is_tomorrow else date.today()
    label = target.strftime("%A, %B %-d")  # e.g. "Friday, July 10"

    calendar = fetch_all_calendars(target)
    data = build_brief_json(calendar, label)
    html = render_email_html(data, label, is_tomorrow)

    subject = f"{'Tomorrow' if is_tomorrow else 'Today'}'s brief: {label}"
    send_email(subject, html)
    print(f"Sent brief for {label} to {os.environ['BRIEF_TO_EMAIL']}")
