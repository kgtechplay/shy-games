# Architecture Notes

## Frontend

### `frontend/src/app/`

Application bootstrap, routing, providers, and app-level guards.

Suggested contents:

- `App.jsx`
- `router.jsx`
- `providers.jsx`

### `frontend/src/features/auth/`

Login flow for the first release.

Suggested pages:

- `LoginPage`
- later: `ForgotPasswordPage`
- later: `SignupPage`

### `frontend/src/features/hub/`

Main landing page after login.

Responsibilities:

- render all available games as cards or icons
- read from a registry so new games can be added without rewriting the page
- show age-appropriate visuals and responsive layout

### `frontend/src/features/audio/`

Shared client-side audio support used across multiple games.

Suggested responsibilities:

- microphone permission handling
- speech capture controls
- audio playback controls
- caption display
- mode toggles for text, audio, or mixed play
- accessibility fallbacks when the device audio path is unavailable

Suggested structure:

```text
audio/
|-- components/
|-- hooks/
`-- services/
```

### `frontend/src/features/games/`

Game framework and reusable pieces.

- `layout/`: standard page shell with title, score area, timer area, and close button
- `components/`: reusable UI pieces for game cards, result banners, rule panels
- `shared/`: common hooks, helpers, constants, and types used by multiple games
- `registry/`: source of truth for game metadata
- `modules/`: one folder per game

Example game module layout:

```text
modules/
`-- sudoku/
    |-- pages/
    |-- components/
    |-- rules/
    |-- state/
    `-- api/
```

Example `Quizzo` module layout:

```text
modules/
`-- quizzo/
    |-- api/
    |-- components/
    |-- pages/
    |-- prompts/
    `-- state/
```

Suggested `Quizzo` frontend responsibilities:

- choose topic and difficulty
- choose interaction mode: text, audio, or both
- render question and answer options
- capture typed or spoken answers
- show score, streak, and feedback
- support replay of spoken questions

## Backend

### `backend/app/api/routes/`

Suggested route groups:

- `auth.py`
- `admin.py`
- `games.py`
- `audio.py`
- `users.py`
- `health.py`

### `backend/app/services/auth/`

Handles:

- login validation
- password hashing
- token/session creation
- future support for email/mobile signup

### `backend/app/services/admin/`

Handles:

- admin login
- create student login ID and password
- reset credentials
- enable or disable accounts

### `backend/app/services/games/`

Shared orchestration for:

- game catalog
- rules retrieval
- score saving
- play history

### `backend/app/services/speech/`

Shared speech layer for all voice-enabled games.

Suggested responsibilities:

- speech-to-text adapter abstraction
- text-to-speech adapter abstraction
- provider failover and retries
- transcript normalization
- audio request validation and rate limits

Suggested subfolders:

- `stt/` for speech-to-text providers
- `tts/` for text-to-speech providers

### `backend/app/game_engine/`

Keeps game logic separate from HTTP routes.

- `base/`: shared interfaces, engine contracts, scoring hooks
- `modules/`: one folder per game

This separation helps when some games are purely client-side while others need backend validation or generated content.

### `backend/app/services/llm/`

Suggested responsibilities:

- prompt templates
- LLM client wrapper
- response validation
- moderation and safety checks
- fallback behavior when model calls fail

Example use cases:

- generating puzzle variations
- creating hints
- adapting difficulty level
- explaining rules in simple language
- generating age-appropriate quiz questions for `Quizzo`

### `backend/app/game_engine/modules/quizzo/`

Suggested responsibilities:

- build the quiz prompt using topic, age band, and difficulty
- request structured question sets from the LLM
- validate that questions and answers are safe and usable
- score player answers
- produce hints or follow-up explanations when needed
- support both text and audio presentation layers

## Database

### First tables to consider

- `admins`
- `users`
- `user_credentials`
- `games`
- `game_sessions`
- `game_scores`
- `user_preferences`
- `question_logs`

### Future-ready additions

- `user_contacts` for email/mobile onboarding
- `user_profiles`
- `achievements`
- `hint_logs`
- `llm_interactions`
- `audio_transcripts`
- `voice_preferences`

## Recommended gameplay model for audio-enabled games

Each game should separate four concerns:

1. `content generation`: question, puzzle, or prompt creation
2. `presentation mode`: text, speech, or both
3. `response capture`: typed input, tap choice, or spoken answer
4. `evaluation`: scoring, hints, retries, and progress updates

This makes `Quizzo` and future games easier to extend without rewriting the entire flow.

## Quizzo flow

1. User selects topic and preferred mode.
2. Backend asks the LLM for a structured question with options and the correct answer.
3. Frontend renders the question as text, audio, or both.
4. User answers by clicking, typing, or speaking.
5. Backend evaluates the answer and returns score, explanation, and next-step data.
6. If audio mode is enabled, the explanation can also be spoken back to the player.

## Extensibility pattern

To add a new game later:

1. Add game metadata to the frontend registry.
2. Add a new frontend module under `frontend/src/features/games/modules/`.
3. Reuse the shared audio feature if the game needs voice input or playback.
4. Add backend engine logic only if the game needs server support.
5. Register backend routes or service handlers if scores, hints, validation, or speech are needed.
6. Add database tables only when the game has unique persistence needs.

This keeps simple games lightweight and more advanced games expandable.
