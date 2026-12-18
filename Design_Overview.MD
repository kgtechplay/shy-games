# Shy Games — Design Overview

This document explains what Shy Games is, how the pieces fit together, and how a new contributor can find their way around the codebase.

For deeper folder-level notes, see [`docs/architecture.md`](docs/architecture.md). For setup commands, see [`README.md`](README.md) and [`backend/SETUP.md`](backend/SETUP.md).

---

## What is Shy Games?

Shy Games is a responsive web app that hosts multiple educational games and puzzles for kids aged **12–16**.

Players:

1. Sign up (username, email, password) and wait for admin approval - or use an admin-created account - then log in.
2. Land on a **Game Hub** that shows available games as cards.
3. Open a game, play it, then close it to return to the hub.
4. Play with text today; the architecture also supports audio and mixed text/audio later.

New games can be added without redesigning the whole app. Each game owns its UI and rules, and reuses shared pieces for login, layout, catalog, LLM calls, and (later) speech.

---

## Product goals

| Goal | How the design supports it |
|------|----------------------------|
| Multiple games in one app | Hub + game registry + per-game modules |
| Safe age-appropriate content | Child-safety skills/prompts next to LLM generation |
| Easy to extend | Frontend module + backend engine + optional routes |
| LLM features stay isolated | Shared `services/llm` client; game-local prompts |
| Voice later without rewrites | Separate `features/audio` and `services/speech` layers |
| Deployable web stack | React (Vite) frontend + FastAPI backend |

---

## High-level architecture

```text
┌──────────────────────────┐         HTTPS / JSON          ┌──────────────────────────┐
│  Frontend (React + Vite) │ ─────────────────────────────▶│  Backend (FastAPI)       │
│                          │                               │                          │
│  Login → Hub → Game UI   │◀───────────────────────────── │  /api/auth, /api/games/* │
│  Auth token in browser   │         JSON responses        │  Game engines + LLM      │
└──────────────────────────┘                               └────────────┬─────────────┘
                                                                        │
                                                                        ▼
                                                              OpenAI (via LLM client)
```

**Today**

- Frontend: React SPA with client-side routing.
- Backend: FastAPI app under `/api`.
- Storage switch via `STORAGE_BACKEND`:
  - `local` (default for local testing): in-memory users, sessions, and Fun@School packs
  - `supabase` (deployed servers): Postgres on Supabase for users, sessions, settings, and Fun@School packs
  - `auto`: `local` when `APP_ENV` is development/test, otherwise `supabase`
- Game content for LLM games: generated at request time using Markdown prompts in each game module.
- Apply `database/migrations/001_initial_schema.sql`, `002_signup_and_approval.sql`, `003_fun_at_school_sources.sql` and `004_fun_at_school_learning.sql` in Supabase (session/direct port) before enabling `STORAGE_BACKEND=supabase`.

---

## End-to-end player journey

```text
Login page
   │  POST /api/auth/login
   ▼
Game Hub
   │  GET /api/games  (catalog of available games)
   ▼
Open a game card (e.g. Quizzo)
   │  Game-specific APIs (e.g. create session, answer)
   ▼
Play → Close → back to Hub
```

### Demo logins (environment-specific)

Local testing (`STORAGE_BACKEND=local`) uses a separate account namespace from hosted Supabase accounts, so test users cannot collide with production data.

| Environment | Login ID | Password | Display name |
|-------------|----------|----------|--------------|
| Local | `local01` | `local-play-123` | Local Shyla |
| Local | `local02` | `local-story-123` | Local Nya |
| Local admin | `localadmin` | `local-admin-123` | Local Admin |
| Hosted admin | `admin` | from `ADMIN_BOOTSTRAP_PASSWORD` | Shy Admin |

Creating a local-reserved login ID on Supabase (or a hosted-reserved ID locally) is blocked by the API.

### Sign-up, approval, and password flows

```text
Sign up (/signup)  -> POST /api/auth/signup  -> user status = draft (cannot log in; login says awaiting approval)
Admin console      -> POST /api/admin/users/{id}/approve -> status = active + 'account_approved' email
                      POST /api/admin/users/{id}/decline -> draft removed (username/email free again)
Change password    -> POST /api/auth/change-password (needs current password)
Forgot password    -> POST /api/auth/forgot-password -> random password emailed, on-screen notice
```

Users have an `email` (unique, case-insensitive) and a `status` (`draft` or `active`). Users created by an admin are active immediately; the email is optional for them but required for forgot-password. The forgot-password reply is deliberately the same whether or not the account exists, and it only changes the password after the email was handed to Gmail successfully. Code lives in `backend/app/services/auth/` (`service.py` = storage, `onboarding.py` = flows that send email).

After login, the frontend stores the access token and sends it on protected API calls. Route guards keep `/hub` and `/games/*` behind a logged-in session, and keep the login page for guests only.

---

## Frontend design

**Location:** `frontend/`

### App shell (`src/app/`)

- Boots the React app and providers.
- Defines routes in `router.jsx`.
- Holds auth context and route guards (`ProtectedRoute`, `PublicOnlyRoute`).

Main routes:

| Path | Page |
|------|------|
| `/` | Login |
| `/hub` | Game Hub |
| `/games/quizzo` | Quizzo |
| `/games/puzzles` | Puzzles |
| `/games/places` | Places |
| `/games/riddles` | Riddles |
| `/games/maths` | Maths (placeholder / coming soon) |
| `/games/read-a-story` | Read a Story |

### Features layout

```text
src/features/
|-- auth/          Login form and login page
|-- hub/           Post-login game selection
|-- audio/         Shared mic / playback helpers (for voice-enabled games)
`-- games/
    |-- components/   GameCard, placeholders
    |-- layout/       GamePageShell (title, close, shared chrome)
    |-- registry/     Local game metadata helper
    |-- shared/       Cross-game helpers
    `-- modules/      One folder per game
```

### How the Hub works

1. After login, `HubPage` calls the backend game catalog (`GET /api/games`).
2. Each game is rendered as a card with name, description, status, and a link into that game’s route.
3. Closing a game returns the player to `/hub` via the shared game page shell.

### Talking to the API

`src/lib/api.js` prefixes requests with `VITE_API_BASE_URL` (default `http://localhost:8000`). Feature services such as `src/services/quizzo.js` wrap game endpoints so pages stay thin.

### Styling and branding

- Global styles live under `src/styles/`.
- Brand assets live under `frontend/public/assets/` (logo, banners).
- Login and Hub use the shared banner and logo components for a consistent first impression.

---

## Backend design

**Location:** `backend/`

Entry point: `app/main.py` — creates the FastAPI app, configures CORS from settings, and mounts `api_router` at `/api`.

### Request layers

```text
HTTP route  →  schema validation  →  auth dependency  →  game/service logic  →  LLM (if needed)
(api/routes)   (schemas/)            (services/auth)     (game_engine/modules)  (services/llm)
```

### Important folders

| Folder | Role |
|--------|------|
| `app/api/routes/` | Thin HTTP endpoints (auth, games catalog, per-game APIs, health) |
| `app/core/` | Settings and environment config (`config.py`) |
| `app/schemas/` | Pydantic request/response models |
| `app/services/auth/` | Login, session tokens, `get_current_user` |
| `app/services/games/` | Game catalog returned to the Hub |
| `app/services/llm/` | Shared OpenAI client wrapper |
| `app/services/speech/` | Future STT/TTS provider isolation |
| `app/services/email/` | Gmail SMTP integration for outbound messages and named content |
| `app/game_engine/modules/` | Per-game business logic, prompts, skills |
| `app/db/`, `app/models/` | Prepared for database-backed persistence |

### API surface (current)

| Area | Prefix | Purpose |
|------|--------|---------|
| Health | `/api` health route | Liveness checks |
| Auth | `/api/auth` | Login, sign-up, change password, forgot password |
| Catalog | `/api/games` | List games for the Hub |
| Quizzo | `/api/games/quizzo` | Config, create session, answer |
| Puzzles | `/api/games/puzzles` | Puzzle generate / evaluate flows |
| Places | `/api/games/places` | Geography questions |
| Riddles | `/api/games/riddles` | Riddle generate / answer flows |
| Story | `/api/games/story` | Story generation for Read a Story |
| Email | `/api/email` | Gmail status, raw send, named content send |
| Admin | `/api/admin` | User management, admin response email, Fun@School pack generation |
| Fun@School | `/api/games/fun-at-school` | Play admin-generated school quiz rounds |

Exact path shapes vary by game; open the matching file under `backend/app/api/routes/` for the contract.

### Admin + Fun@School

- Bootstrap admin login comes from `ADMIN_BOOTSTRAP_USERNAME` / `ADMIN_BOOTSTRAP_PASSWORD`.
- Admins use `/admin` to create players, reset passwords, set **admin response email**, and send topic prompts to the LLM.
- Generated packs power **Fun@School** (`/games/fun-at-school`): multiple-choice or text answers, end-of-round review, and result email via the Gmail module. When learning content is generated, players can open the topic write-up and any attached images with **Learn**.

Outbound email uses Gmail SMTP (`backend/app/services/email/`). Keep `ENABLE_EMAIL_FEATURES=false` until `GMAIL_SENDER_EMAIL` and `GMAIL_APP_PASSWORD` are set. See `backend/app/services/email/README.md`.

### Configuration

Settings are loaded from environment variables / `backend/.env` via `app/core/config.py`. Important values include:

- `CORS_ORIGINS` — allowed frontend origins (comma-separated in deploy env)
- `OPENAI_API_KEY` / `OPENAI_MODEL` — LLM access
- `OPENAI_REASONING_EFFORT` — GPT-6 reasoning level (`medium` by default). These models reject a custom temperature, so game generation does not send one.
- `LLM_TIMEOUT_SECONDS` — request timeout for model calls

Never commit real secrets. Use `.env` locally and platform env vars in production (for example Render).

---

## Games currently in the product

| Game | Status | Role |
|------|--------|------|
| **Quizzo** | Ready to try | Topic quiz generated by LLM; session + scoring |
| **Puzzles** | Ready to try | Logic / puzzle challenges with LLM generation and answer evaluation |
| **Places** | Ready to try | Capitals, flags, landmarks — one question at a time |
| **Riddles** | Ready to try | Short brain teasers with explanations |
| **Read a Story** | Ready to try | Guided story moments from the story engine |
| **Maths** | Coming soon | Placeholder UI; not fully wired like the LLM games |

Hub catalog source of truth on the backend: `backend/app/services/games/catalog.py`.  
Frontend also keeps a registry helper in `frontend/src/features/games/registry/games.js` for local metadata.

---

## How an LLM-backed game works

Most playable games follow the same pattern:

1. **Frontend** collects player choices (topic, difficulty, or free-text seed).
2. **Route** validates input and confirms the user is authenticated.
3. **Game engine service** loads Markdown prompts/skills from that game’s folder.
4. **LLM client** calls OpenAI and returns structured content.
5. **Service** validates / normalizes the model output into API schemas.
6. **Frontend** renders the question/story/puzzle and collects the answer.
7. **Answer endpoint** (where applicable) scores or explains and returns the next step.

### Quizzo example

```text
Player picks topic / options
        │
        ▼
POST /api/games/quizzo/sessions
        │
        ▼
quizzo/service.py builds prompts from:
  prompts/generate_quiz.md, generate_topics.md, structured_output.md
  skills/child_safety_guardrails.md
        │
        ▼
OpenAI returns structured questions
        │
        ▼
Player answers → POST .../sessions/{id}/answer → score + feedback
```

### Prompts and skills strategy (hybrid)

- **Game-local first** — if a prompt depends on that game’s rules, tone, scoring, or JSON shape, keep it under  
  `backend/app/game_engine/modules/<game>/prompts/` or `.../skills/`.
- **Shared later** — only move fragments into `backend/app/services/llm/prompts/shared/` or `.../skills/shared/` when multiple games reuse them with little change.

Typical shared concerns: age-appropriate language, safety, structured JSON contracts, voice-friendly wording.

---

## Auth model (current vs intended)

### Current (demo-friendly)

- Users are hardcoded in `backend/app/services/auth/service.py`.
- Successful login creates an in-memory bearer token.
- Protected routes depend on `get_current_user`.

This is enough to exercise Hub + games locally and on early cloud deploys.

### Intended product direction

- Admins create student credentials.
- Credentials and sessions move into PostgreSQL.
- Later: email/mobile signup, preferences, scores, and play history (`docs/architecture.md` lists suggested tables).

---

## Adding a new game (checklist)

1. **Frontend**
   - Add a module under `frontend/src/features/games/modules/<game>/`.
   - Add a page and wire a route in `frontend/src/app/router.jsx`.
   - Add a service client under `frontend/src/services/` if the game needs APIs.
   - Reuse `GamePageShell` for consistent chrome (title, close → hub).
2. **Backend**
   - Add engine code under `backend/app/game_engine/modules/<game>/` (prompts/skills local first).
   - Add Pydantic schemas under `backend/app/schemas/`.
   - Add routes under `backend/app/api/routes/` and register them in `backend/app/api/router.py`.
3. **Catalog**
   - Register the game in `backend/app/services/games/catalog.py` so it appears on the Hub.
   - Update the frontend registry if you use it for local metadata.
4. **Optional**
   - Reuse shared audio/speech layers when voice is required.
   - Extract shared LLM instructions only after real reuse appears.
   - Add DB tables only when the game needs durable state.

---

## Repository map (mental model)

```text
Shy Games/
|-- frontend/                 Player-facing React app
|-- backend/                  FastAPI API + game engines + LLM
|-- database/                 Future schema, migrations, seeds
|-- docs/                     Architecture and design notes
|-- infra/                    Deployment-related assets
|-- Design_Overview.MD        This guide
|-- README.md                 Quick start and product summary
|-- Shy Logo.png / banners    Branding assets (also copied under frontend/public)
```

Ignore locally (not for GitHub): `.env`, `backend/.venv/`, `frontend/node_modules/`, `frontend/dist/`, Python `__pycache__`.

---

## How to run the full stack locally

You need **both** processes for login → hub → LLM games.

**Backend**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# set OPENAI_API_KEY (and other vars) in backend/.env
uvicorn app.main:app --reload
```

**Frontend**

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL (usually `http://localhost:5173`), sign in with a demo account, then open a game from the Hub.

---

## Design principles to preserve

1. **Hub is catalog-driven** — don’t hardcode a one-off layout for every new game.
2. **Routes stay thin** — put rules and LLM orchestration in `game_engine`, not in route handlers.
3. **Prompts live with the game** until they are clearly shared.
4. **Safety is part of generation** — child-appropriate guardrails belong next to the content that can go wrong.
5. **Presentation is separate from content** — generate structured data once; render as text now, audio later.
6. **Secrets stay out of Git** — configure keys and CORS through environment variables.

---

## Where to read next

| Document | Use it for |
|----------|------------|
| [`README.md`](README.md) | Stack overview, folder tree, run commands |
| [`docs/architecture.md`](docs/architecture.md) | Frontend/backend folder responsibilities, Quizzo flow, extensibility |
| [`backend/SETUP.md`](backend/SETUP.md) | Python venv and dependency install |
| Game `README.md` files under each module | Game-specific prompt and responsibility notes |

Welcome to the project — start at login, follow one game (Quizzo is the best teaching example) from page → service → route → engine → prompt, and the rest of the system will feel familiar.
