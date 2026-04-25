# Shy Games

High-level starter structure for a responsive web app that hosts multiple games and puzzles for kids aged 12-16.

## Proposed stack

- Frontend: React
- Backend: Python API
- Database: PostgreSQL
- AI features: isolated LLM service layer
- Speech features: shared audio input/output layer for voice-enabled gameplay

## Core product flow

1. Admin creates login IDs and passwords for users.
2. User logs in from the web app.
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

## Suggested next build steps

1. Create the React app shell with routes for login, hub, and game detail pages.
2. Create the Python backend app shell with auth, admin, games, audio, and health routes.
3. Define the first database schema for users, admins, games, play sessions, and optional voice preferences.
4. Build `Quizzo` end to end as the first sample game to validate text and audio flows.
