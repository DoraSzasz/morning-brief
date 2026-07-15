# Demo calendar events

Add these fake events to your throwaway demo calendar (today and tomorrow). They
are written so the brief produces a clean result: a clear Three That Matter, a
Decision Due, a Cut List, and they exercise the demo rules in `demo_rules.txt`
(standup and Office Hours always cut; "board", "contract", "1:1" ranked up).

Everything here is invented. Nothing personal.

## Today

| Time  | Title                    | Notes (paste into the event description) |
|-------|--------------------------|------------------------------------------|
| 08:00 | Team standup             | *(leave blank)* |
| 09:00 | Board deck review        | Decide which three metrics lead the deck. CFO wants it locked today. |
| 10:30 | 1:1 with manager         | Promotion timeline and the headcount ask. |
| 11:00 | Recruiter call           | Cold outreach. Probably skippable. |
| 13:00 | Partner contract sync    | Deal stalled. They want a signed timeline commitment today. |
| 14:00 | Office Hours             | *(leave blank)* |
| 16:00 | Vendor pitch             | Inbound sales. Low priority. |
| 17:30 | Gym                      | *(leave blank)* |

**What the brief should do with today:** Three that matter = Board deck review,
Partner contract sync, 1:1 with manager. Decisions due = lock the three deck
metrics (CFO, today) and the partner timeline commitment (today). Cut list =
Team standup, Recruiter call, Office Hours, Vendor pitch.

## Tomorrow

| Time  | Title                       | Notes |
|-------|-----------------------------|-------|
| 08:00 | Team standup                | *(leave blank)* |
| 09:30 | Board offsite prep          | Finalize the agenda. Chair needs it approved before Friday. |
| 11:00 | Contract redline review     | Legal flagged two clauses. Decide push or accept by end of day. |
| 12:30 | Lunch with a mentor         | Career check-in. |
| 15:00 | Office Hours                | *(leave blank)* |
| 16:30 | Vendor demo                 | Second-round sales call. Low priority. |

**What the brief should do with tomorrow:** Three that matter = Board offsite
prep, Contract redline review, Lunch with a mentor. Decisions due = approve the
offsite agenda (chair, before Friday) and the contract redline (end of day). Cut
list = Team standup, Office Hours, Vendor demo.

## Optional: show the conflict feature
If you want to demo cross-calendar conflict detection, make a **second** demo
calendar and add one event at the same time as an existing one (a different
title, e.g. "Investor call" at 13:00 opposite "Partner contract sync"). Point
`fetch_all_calendars` at both demo feeds. The brief flags the clash at the top.
