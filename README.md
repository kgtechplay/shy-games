# Shy Games

High-level starter structure for a responsive web app that hosts multiple games and puzzles for kids aged 12-16.

## Proposed stack

- Frontend: React
- Backend: Python API
- Database: PostgreSQL
- AI features: isolated LLM service layer
- Speech features: shared audio input/output layer for voice-enabled gameplay

## Core product flow

1. New users sign up (unique username, unique email, password). The account starts as a **Draft**.
   Admins can also create accounts directly.
2. An admin approves the draft; the user gets a confirmation email, then logs in from the web app.
3. User lands on the main hub page with game icons.
4. User opens a game, plays it, and can close it to return to the hub.
5. Games can support text, audio, or mixed-mode play for prompts and answers.
6. New games can be added later without changing the overall app structure.

## Folder structure

```text
Shy Games/
|-- frontend/
|   |-- public/
|   |   `-- assets/
|   |       `-- games/
|   `-- src/
|       |-- app/
|       |-- components/
|       |   |-- common/
|       |   `-- layout/
|       |-- features/
|       |   |-- audio/
|       |   |   |-- components/
|       |   |   |-- hooks/
|       |   |   `-- services/
|       |   |-- auth/
|       |   |   |-- components/
|       |   |   `-- pages/
|       |   |-- games/
|       |   |   |-- components/
|       |   |   |-- layout/
|       |   |   |-- modules/
|       |   |   |-- registry/
|       |   |   `-- shared/
|       |   `-- hub/
|       |       `-- pages/
|       |-- hooks/
|       |-- lib/
|       |-- services/
|       `-- styles/
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |   `-- routes/
|   |   |-- core/
|   |   |-- db/
|   |   |-- game_engine/
|   |   |   |-- base/
|   |   |   `-- modules/
|   |   |-- models/
|   |   |-- schemas/
|   |   |-- services/
|   |   |   |-- admin/
|   |   |   |-- auth/
|   |   |   |-- games/
|   |   |   `-- llm/
|   |   |       |-- prompts/
|   |   |       |   `-- shared/
|   |   |       `-- skills/
|   |   |           `-- shared/
|   |   |   `-- speech/
|   |   `-- utils/
|   `-- tests/
|       |-- api/
|       |-- game_engine/
|       `-- services/
|-- database/
|   |-- migrations/
|   |-- schema/
|   `-- seeds/
|-- docs/
`-- infra/
```

## Design notes

- `frontend/src/features/games/modules/` is where each game gets its own UI, rules, and page flow.
- `frontend/src/features/audio/` should contain reusable microphone, playback, caption, and voice-mode helpers.
- `frontend/src/features/games/registry/` should contain a config-driven list of games for the main hub.
- `backend/app/game_engine/modules/` is where each game-specific backend engine can live.
- `backend/app/services/llm/` keeps LLM prompts, adapters, and safety logic separate from game rules.
- `backend/app/services/speech/` should isolate speech-to-text and text-to-speech providers from game logic.
- `database/migrations/` supports a future move from admin-created credentials to email and mobile signup.

## Prompts and skills approach

Use a hybrid approach for Markdown-based prompts and skill instructions:

- keep game-specific prompts and skills inside the game module
- keep only truly reusable prompt fragments and shared skill rules in a common LLM library

Recommended rule:

- local first: if a prompt depends on a game's rules, tone, scoring, topic flow, or output format, store it with that game
- shared later: if the same instruction is reused by multiple games with minimal changes, move it to the shared library

Examples of shared items:

- age-appropriate language guidance
- safe content rules
- structured JSON output contracts
- voice-friendly answer formatting
- reusable hint patterns

## Audio-first example: Quizzo

`Quizzo` is a good first game for the architecture because it combines:

- LLM-generated topic questions
- text or spoken questions
- text or spoken answer options
- typed or spoken user answers
- future difficulty tuning based on player performance

The game should let the player choose a mode like:

- text only
- audio only
- text plus audio

For `Quizzo`, the main quiz-generation and answer-evaluation prompts should live in the `quizzo` module, while common LLM building blocks should live in the shared backend prompt or skill library.

## Suggested next build steps

1. Create the React app shell with routes for login, hub, and game detail pages.
2. Create the Python backend app shell with auth, admin, games, audio, and health routes.
3. Define the first database schema for users, admins, games, play sessions, and optional voice preferences.
4. Build `Quizzo` end to end as the first sample game to validate text and audio flows.

## Run locally

### Frontend-only testing now

The current app pages can be tested without the backend because the login, hub, and game pages are placeholder UI flows.

```powershell
cd frontend
npm install
npm run dev
```

### Full-stack testing now

The starter app now includes a working backend login endpoint and a protected game hub, so run both backend and frontend for the full flow.

Backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Local-only test logins (`STORAGE_BACKEND=local`):

- `local01` / `local-play-123`
- `local02` / `local-story-123`
- Admin: `localadmin` / `local-admin-123` (opens `/admin`)

Hosted/Supabase logins (`STORAGE_BACKEND=supabase`):

- Admin: `admin` / value from `ADMIN_BOOTSTRAP_PASSWORD`
- Optional hosted demo players only if `HOSTED_SEED_DEMO_PLAYERS=true` (`host01`, `host02`)
- Do **not** reuse `local*` login IDs on the hosted database

### Sign-up, approval, and passwords

- **Sign up** (`/signup`): username (unique), email (unique, case-insensitive), password. Creates a **draft** account that cannot log in yet.
- **Approve** (admin console, *Pending Approvals*): activates the account and emails the user (`account_approved` template). **Decline** removes the request so the username/email can be reused.
- **Change password** (`/change-password`, logged-in users): requires the current password.
- **Forgot password** (`/forgot-password`): a random temporary password is emailed to the account's email and the screen shows a notice. The user can then use Change Password. Requests are limited to one per minute per account, and the reply never reveals whether an account exists.
- Email must be enabled and configured (`ENABLE_EMAIL_FEATURES`, Gmail settings) for approval and reset emails. Without it, approval still works (the admin sees the email was not sent) but password resets are refused so no one is locked out.
- Set `FRONTEND_BASE_URL` on the hosted server so the sign-in link in emails points at your site.

Fun@School packs are created from a **Name** plus optional **pasted source text** and/or an **attached file** (TXT, MD, CSV, PDF, DOCX); both are sent to the LLM so the questions are based on that material. **Generate Learning Content** is on by default: the LLM also writes a topic explanation, and the admin can attach up to 4 images. Players open that write-up with **Learn**. Packs are **Active** by default and can be **Archived** from the admin console; only Active packs are available to players. Run `database/migrations/003_fun_at_school_sources.sql` and `database/migrations/004_fun_at_school_learning.sql` on Supabase for this.

Admin can create players, reset passwords, set the **admin response email**, and generate **Fun@School** question packs by topic through the LLM. Players then play Fun@School from the hub; end-of-round results are emailed to that admin response address when Gmail is enabled.

### Storage: local vs Supabase

Set this in `backend/.env`:

- `STORAGE_BACKEND=local` — use in-memory storage while testing locally (default for `APP_ENV=development`)
- `STORAGE_BACKEND=supabase` — use the Supabase Postgres credentials on a deployed server
- `STORAGE_BACKEND=auto` — picks local for development/test, Supabase otherwise

Local and hosted bootstrap accounts are intentionally different so test data cannot collide with production users. Keep Supabase `SUPABASE_DB_*` values in `.env` so production can switch without code changes. Run `database/migrations/001_initial_schema.sql` and then `database/migrations/002_signup_and_approval.sql` in the Supabase SQL editor before enabling Supabase mode.

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

### Practical rule

- use frontend only if you just want to inspect static page layout
- use backend and frontend together for the working login-to-hub flow
- keep both running once game APIs, database access, or LLM features are wired in

## Android app icons, splash screen, and Play Store graphics

The artwork is generated from the logo/banner so it can be rebuilt at any time:

```powershell
cd frontend
pip install pillow numpy        # one-time, only needed for artwork generation
npm run assets:android          # builds assets/ then writes android/app/src/main/res/*
```

- `frontend/scripts/make_app_assets.py` crops the high-resolution logo out of `public/assets/Shy_Banner_New.png` (`Shy Logo.png` is only 173x175 px) and creates the icon, adaptive-icon layers and splash sources in `frontend/assets/`.
- `@capacitor/assets` turns those into every Android density (launcher, round, adaptive, splash).
- `frontend/store-assets/google-play/` holds the Play Store listing images (512x512 icon, 1024x500 feature graphic) and `screenshots/` (1080x1920 phone screenshots).
- `frontend/store-assets/google-play/store-listing.md` has the app name, short and full descriptions, and release notes.
- `frontend/store-assets/google-play/play-console-answers.md` has suggested answers for the Data safety, content rating, target audience, and account deletion forms.

Public pages the Play Console needs (no sign-in required): `/privacy` (privacy policy), `/terms`, `/child-policy`, and `/delete-account` (account deletion). The contact address on these pages is the admin response email.