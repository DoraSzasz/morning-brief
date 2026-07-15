"""Try the engine on fake data first.

Before you touch your real calendar, confirm the engine works. This needs only
your ANTHROPIC_API_KEY set. No Google, no Outlook.

Run it:  python3 try_mock.py
"""

from morning_brief import build_brief

mock_calendar = [
    {"start": "08:00", "title": "Team standup", "notes": ""},
    {"start": "09:00", "title": "Model eval review",
     "notes": "Decide whether to lock the current version before the next run."},
    {"start": "10:30", "title": "1:1 with manager",
     "notes": "Course reimbursement and next-role conversation."},
    {"start": "11:00", "title": "Recruiter call",
     "notes": "Cold outreach. Probably skippable."},
    {"start": "13:00", "title": "Partner contract sync",
     "notes": "Agreement still stalled. They want a timeline commitment today."},
    {"start": "15:00", "title": "Demo prep",
     "notes": "Reschedule the on-site. Confirm the dataset is ready."},
    {"start": "16:00", "title": "Vendor pitch", "notes": "Inbound sales. Low priority."},
    {"start": "17:00", "title": "Gym", "notes": ""},
]

if __name__ == "__main__":
    print(build_brief(mock_calendar))
