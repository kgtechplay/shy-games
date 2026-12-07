# Fun@School Engine

Admin-generated school quiz packs for ages 12-16.

## Flow

1. Admin sends a topic + optional prompt through `/api/admin/fun-at-school/generate`.
2. The LLM returns a mix of multiple-choice (4 options) and text-entry questions.
3. Players start a published pack from `/games/fun-at-school`.
4. Answers are collected without revealing results until the round ends.
5. Finish returns score, correct answers, explanations, and emails the admin response inbox.

## Local assets

- `prompts/generate_pack.md`
- `prompts/structured_output.md`
- `skills/child_safety_guardrails.md`
