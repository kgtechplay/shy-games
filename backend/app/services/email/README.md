# Gmail / Email Integration

Shared backend module for sending outbound messages through Gmail SMTP.

Games, admin flows, and future content jobs should call this service instead of talking to Gmail directly.

## What this module provides

- Gmail SMTP sender (`client.py`) using an App Password
- High-level helpers (`service.py`) for raw messages and named content kinds
- Starter templates (`templates.py`) for content that will be identified later
- Authenticated API routes under `/api/email`

## Setup

1. Use a Gmail account (or Google Workspace mailbox) that will send as Shy Games.
2. Turn on 2-Step Verification for that Google account.
3. Create an [App Password](https://myaccount.google.com/apppasswords) for "Mail".
4. Put values in `backend/.env`:

```env
ENABLE_EMAIL_FEATURES=true
GMAIL_SENDER_EMAIL=your-gmail-address@gmail.com
GMAIL_APP_PASSWORD=your-16-char-app-password
GMAIL_SMTP_HOST=smtp.gmail.com
GMAIL_SMTP_PORT=587
EMAIL_FROM_NAME=Shy Games
```

5. Install dependencies if needed (`email-validator` is listed in `requirements.txt`).
6. Restart the API process so settings reload.

## API

All routes require a logged-in bearer token.

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/email/status` | Check whether email is enabled and configured |
| `POST` | `/api/email/send` | Send a raw subject/body message |
| `POST` | `/api/email/send-content` | Send a named content template with context |

### Raw send example

```json
{
  "to": ["parent@example.com"],
  "subject": "Hello from Shy Games",
  "text_body": "This is a test message.",
  "html_body": "<p>This is a test message.</p>",
  "content_kind": "custom"
}
```

### Named content example

```json
{
  "to": ["player-family@example.com"],
  "content_kind": "welcome",
  "context": {
    "display_name": "Shyla"
  }
}
```

## Content kinds ready for later product use

| Kind | Intended use |
|------|----------------|
| `custom` | One-off / fully custom subject and body |
| `welcome` | First-login or invite welcome note |
| `credentials` | Admin-created login ID / temporary password |
| `game_summary` | Share a play summary with a parent/guardian |
| `admin_alert` | Operational or moderation alerts |
| `account_approved` | Sent when an admin approves a sign-up (context: `display_name`, `login_id`, `login_url`) |
| `password_reset` | Emailed temporary password (context: `display_name`, `login_id`, `temporary_password`, `login_url`) |

Add or refine templates in `templates.py` as message content is finalized. Other backend modules can also call `send_message(...)` from `service.py` without going through HTTP.

## Design notes

- Keep provider details inside this folder so game engines stay clean.
- Prefer templates for recurring product messages; use raw send for experiments and one-offs.
- Do not commit real Gmail App Passwords.
- Leave `ENABLE_EMAIL_FEATURES=false` until credentials are ready.
