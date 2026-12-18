# Fun@School Engine

Admin-generated school quiz packs for ages 12-16.

## Flow

1. Admin sends a **name** + optional prompt through `/api/admin/fun-at-school/generate` (multipart form). The admin can also paste **source text** and/or attach a **file** (txt, md, csv, pdf, docx; 5 MB; 40,000 characters of text per input). Both are sent to the LLM and the questions are based on them. Text extraction lives in `app/services/documents.py`.
2. The LLM returns a mix of multiple-choice (4 options) and text-entry questions. If **Generate Learning Content** is enabled (the default), the same call also returns a topic write-up. The admin may attach PNG, JPEG, or WebP images for that write-up. Players open it with `GET /api/games/fun-at-school/packs/{id}/learn`. If source material was given, or learning content was requested, and the LLM fails, nothing is saved.
3. Packs are **Active** (default) or **Archived** (`PUT /api/admin/fun-at-school/packs/{id}/status`). Only Active packs are listed for, and playable by, players.
   Players start an active pack from `/games/fun-at-school`.
4. Answers are collected without revealing results until the round ends.
5. Finish returns score, correct answers, explanations, and emails the admin response inbox.

## Local assets

- `prompts/generate_pack.md`
- `prompts/structured_output.md`
- `skills/child_safety_guardrails.md`
