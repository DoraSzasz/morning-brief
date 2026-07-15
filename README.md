# The Morning Brief

A calendar app shows you everything. A brief shows you what matters. An LLM
closes the gap in a single call.

This is the companion build to *One Person, One Unicorn · Post 1*. One model
call turns your raw calendar into a one-page brief: the two meetings that
actually decide your week, the decisions due and by when, and what to walk in
knowing. Read with your coffee, prepped before 6 AM.

## How it's wired

The design is the lesson. One function **fetches**, one function **reasons**,
and you can swap either side without breaking the other.

```
fetch_all_calendars()  ──►  build_brief()  ──►  one-page brief
   (Google / Outlook)         (Claude)
```

- `morning_brief.py` — the engine (`build_brief`) plus the fetchers.
- `try_mock.py` — run the engine on fake data, no calendars needed.
- `authorize.py` — one-time Google OAuth, saves a read-only token.

## The files at a glance

| File | What it does |
|------|--------------|
| `morning_brief.py` | Engine + fetchers + HTML email + `main` |
| `try_mock.py` | Test the engine on fake data (prints text) |
| `preview_email.py` | Render the HTML email from fake data, no sending |
| `authorize.py` | One-time Google authorization (per account) |
| `requirements.txt` | Dependencies |

---

## Quick start (fake data, ~2 minutes)

Confirm the engine works before wiring it to anything real. A virtual
environment (`.venv`) keeps these dependencies isolated from the rest of your
machine.

```bash
python3 -m venv .venv                         # create it (once)
source .venv/bin/activate                     # activate it (each new shell)
pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-key-here"      # from the Anthropic console
python3 try_mock.py
```

You get back the three that matter, the decisions due with names and deadlines,
and a cut list. If that looks right, the engine is good.

> On a Mac, add the `export` line to `~/.zshrc` so it persists across sessions.
> Run `deactivate` to leave the virtual environment.

---

## Wire it to your real calendar

The engine never changes. All that changes is where the calendar comes from.

### Step 1 — Install

```bash
python3 -m venv .venv          # if you haven't already
source .venv/bin/activate
pip install -r requirements.txt
```

The iCal libraries (`icalendar`, `recurring-ical-events`) power the default
path. `google-*` (OAuth) and `msal` (Outlook) are only needed for those
alternatives.

### Step 2 — Set your API key

Get a key from the [Anthropic console](https://console.anthropic.com/) and put
it in your environment, so no secret ever lives in your code.

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

### Step 3 — Get your secret iCal URL (the default path)

This is the recommended way to connect Google Calendar. It uses a private `.ics`
link, which is a plain HTTPS fetch — no OAuth, no Google login — so it works
even if your account is in Google's **Advanced Protection Program** (the OAuth
route below is blocked for those accounts).

In Google Calendar on the web:

1. **Settings** (gear icon) → **Settings**.
2. Left sidebar → under **Settings for my calendars**, click your calendar.
3. Scroll to **Integrate calendar** → copy the **Secret address in iCal
   format** (it ends in `/basic.ics`).

> Treat that URL like a password. Anyone who has it can read your calendar. It
> lives only in an env var, never in the code or git.

### Step 4 — Point the script at your calendars

`fetch_all_calendars()` reads three feeds by default, each from its own env var:

| Env var | Calendar | Source label |
|---------|----------|--------------|
| `ICAL_URL_PERSONAL` | Personal Google (Gmail) | `Gmail (personal)` |
| `ICAL_URL_WORK` | Work Outlook / Microsoft 365 | `Outlook (work)` |
| `ICAL_URL_COACHING` | Coaching Google calendar | `Google (coaching)` |

Each value is that calendar's secret `.ics` URL (Step 3 for Google; the
Outlook section below for Microsoft 365). To add, remove, or relabel calendars,
edit the lines in `fetch_all_calendars()` — one `fetch_ical(...)` call per feed.

You don't export these by hand each time. They live in `run.sh` (gitignored)
alongside your API keys — see **Schedule both runs** below. To test once from
your shell:

```bash
export ANTHROPIC_API_KEY="..." RESEND_API_KEY="..." BRIEF_TO_EMAIL="you@example.com"
export ICAL_URL_PERSONAL="..." ICAL_URL_WORK="..." ICAL_URL_COACHING="..."
python3 morning_brief.py            # today's brief, emailed to you
python3 morning_brief.py tomorrow   # tomorrow's brief
```

Or just fill in `run.sh` and run `./run.sh`.

> Heads up: iCal feeds are cached by the provider, so they can lag reality by a
> bit. Fine for a brief of the day ahead; not real-time.

---

## Alternative: the Google Calendar API (OAuth)

Only if your account is **not** in Advanced Protection. This is what the post
describes. In the [Google Cloud Console](https://console.cloud.google.com/):
create a project, enable the **Google Calendar API**, then create an **OAuth
client ID** of type **Desktop app**. Download the file and save it next to the
script as `credentials.json`. Then authorize once per account:

```bash
python3 authorize.py                                # saves token_work.json
OUTPUT=token_personal.json python3 authorize.py     # a second account
```

It opens a browser, you approve **read-only** access, and it saves a token file.
To use this path, swap the fetcher lines in `fetch_all_calendars()`:

```python
events += fetch_google_calendar("token_work.json", "Gmail (work)")
```

> If you hit **"Access blocked ... not approved by Advanced Protection"
> (Error 400: policy_enforced)**, your account is in Advanced Protection and
> this route will not work. Use the secret iCal URL in Step 3 instead.

---

## The Outlook (work) feed

The work calendar is a Microsoft 365 / Outlook feed, wired in as `ICAL_URL_WORK`.
Outlook works exactly like Google here: publish the calendar to get a secret
`.ics` link, no app registration needed. In **Outlook on the web**:

1. **Settings** (gear) → **Calendar** → **Shared calendars**.
2. Under **Publish a calendar**, pick the calendar and set permission to
   **"Can view all details"**.
3. Click **Publish** and copy the **ICS** link (may start with `webcal://` —
   that's fine, the fetcher converts it).

Put that link in `ICAL_URL_WORK`. The same `fetch_ical` function handles it —
every source, however different, becomes the same handful of keys before it
reaches the engine. That is the whole trick: the brief can catch a 1 PM work
meeting colliding with a 1 PM personal commitment, because it is the only thing
looking at both at once.

> Same rules as the Google iCal URL: treat it as a secret (env var only), and
> expect some caching lag — Outlook's published feed can be slower to update
> than Google's.
>
> **If your employer has disabled external publishing** (common on locked-down
> Microsoft 365 tenants), the URL returns a login page instead of calendar data
> and you'll get a clean `Outlook (work)` error. In that case switch just that
> feed to the authenticated Graph API below.

### Alternative: the Microsoft Graph API (OAuth)

If you'd rather use the authenticated API, register an app once in the
[Azure portal](https://portal.azure.com/) (**Azure Active Directory → App
registrations**), grant it **Calendars.Read**, and use the client ID / tenant ID
with `fetch_outlook_calendar(...)`. The published ICS link above is simpler and
needs none of that.

---

## Email delivery (Resend)

The brief is emailed to you as a clean HTML page. Delivery goes through
[Resend](https://resend.com), a transactional email service — no Gmail app
password needed (which matters, since Advanced Protection blocks those).

1. Sign up at [resend.com](https://resend.com) (free tier is plenty).
2. **API Keys → Create API Key**, copy it.
3. Set these env vars:

```bash
export RESEND_API_KEY="re_..."
export BRIEF_TO_EMAIL="you@example.com"   # where the brief lands
# BRIEF_FROM_EMAIL is optional. The default (onboarding@resend.dev) can only
# email the address that owns your Resend account — perfect for sending to
# yourself. To send elsewhere, verify a domain in Resend and set a sender on it.
```

**Preview the format first** (renders from the mock calendar, sends nothing —
needs only `ANTHROPIC_API_KEY`):

```bash
python3 preview_email.py
open brief_preview.html      # macOS
```

**Send a real one now:**

```bash
python3 morning_brief.py            # today's brief, emailed
python3 morning_brief.py tomorrow   # tomorrow's brief, emailed
```

> The brief contains your calendar details, so it passes through Resend's
> servers. That is the tradeoff for email delivery. If that gives you pause for
> the coaching calendar especially, keep it to the file output instead (print to
> a dated file rather than calling `send_email`).

---

## Schedule both runs (launchd, macOS)

Two schedules: **evening** sends tomorrow's brief so you can prep the night
before, **morning** sends today's so it is waiting with your coffee.

On a **laptop, use launchd, not cron.** cron does not run while the Mac is
asleep, so a 5 AM cron job is skipped every night the lid is closed. A launchd
agent with a calendar schedule has the property cron lacks: if the Mac was
asleep at the scheduled time, it runs the job the moment you next wake it. So a
missed 5 AM run fires when you open the lid at 6:45 and the brief is waiting.

Everything the schedule needs lives in `run.sh` (secrets + venv python), so the
agents just call it. First set up `run.sh`:

```bash
cp run.sh.example run.sh
chmod +x run.sh
# edit run.sh — paste your keys and iCal URLs
```

The two agents live in `launchd/`:

| File | Fires | Runs |
|------|-------|------|
| `com.morningbrief.evening.plist` | 9:00 PM | `run.sh tomorrow` |
| `com.morningbrief.morning.plist` | 5:00 AM | `run.sh` |

Install and load them:

```bash
cp launchd/com.morningbrief.*.plist ~/Library/LaunchAgents/
for label in morning evening; do
  launchctl bootstrap "gui/$(id -u)" \
    ~/Library/LaunchAgents/com.morningbrief.$label.plist
done
launchctl list | grep morningbrief          # both should be listed
```

**Test one now** (sends a brief immediately, verifies the whole chain):

```bash
launchctl kickstart -k gui/$(id -u)/com.morningbrief.morning
cat launchd.out.log      # -> "Sent brief for ... to ..."
cat launchd.err.log      # a LibreSSL warning here is harmless
```

**Managing the agents:**

```bash
# Change a time: edit the .plist's Hour/Minute, copy to ~/Library/LaunchAgents,
# then reload:
launchctl bootout   "gui/$(id -u)/com.morningbrief.morning"
launchctl bootstrap "gui/$(id -u)" ~/Library/LaunchAgents/com.morningbrief.morning.plist

# Stop the schedule entirely:
launchctl bootout "gui/$(id -u)/com.morningbrief.morning"
launchctl bootout "gui/$(id -u)/com.morningbrief.evening"
```

`run.sh` and the run logs are gitignored — the `.plist` files carry no secrets
(they just point at `run.sh`), so those are safe to keep in the repo.

> **Linux / an always-on machine?** Use cron instead — it's reliable there
> because the machine never sleeps. `crontab -e`, then:
> `0 21 * * * /path/to/morning_brief/run.sh tomorrow` and
> `0 5 * * * /path/to/morning_brief/run.sh`.

---

## Which brain? A word on privacy

This uses Claude by default, because the job is judgment and you want the
strongest reasoning. But a calendar can hold patient initials, a counterparty
name, an unannounced deal, an interview you have not mentioned to your employer.
**Look before you send.** If your event titles and notes are safe to leave your
machine, use Claude. If they are not, run the same brief on a local model
instead so nothing leaves your laptop. Claude by default, local the moment the
data would make you hesitate.

---

## Safety notes

- `.gitignore` excludes the secret-bearing files: `credentials.json`,
  `token_*.json`, `run.sh`, `brief_*.txt`, and `brief_*.html`. Never commit
  them. Keep secrets in `run.sh`, not in `run.sh.example` (which is committed).
- The iCal URLs and your API keys are bearer secrets — anyone with them has your
  data. If one leaks, reset the iCal address in the calendar's settings and
  rotate the API key in its console.
- Google/Outlook access is **read-only** — via the iCal feed or read-only
  scopes. The script cannot modify your calendars.
- Email delivery routes the brief (calendar details) through Resend. Keep any
  calendar you don't want leaving your machine on file output instead.
