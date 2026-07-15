"""Authorize one Google account. Run this once per account.

It opens a browser, you approve read-only access, and it saves a token file.
Give each account its own file name.

  python3 authorize.py                 # saves token_work.json
  OUTPUT=token_personal.json python3 authorize.py   # a second account

Read-only is deliberate. The script can look at your calendar. It cannot change
or delete anything.
"""

import os

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
OUTPUT = os.environ.get("OUTPUT", "token_work.json")

if __name__ == "__main__":
    flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
    creds = flow.run_local_server(port=0)
    with open(OUTPUT, "w") as f:
        f.write(creds.to_json())
    print(f"Saved {OUTPUT}. Once per account.")
