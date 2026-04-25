# Quizzo Game Engine

This module should contain the backend logic for the `Quizzo` game.

Suggested responsibilities:

- generate quiz questions from an LLM
- validate structured outputs
- score answers
- create hints or explanations
- support topic, difficulty, and age-based variations
- return data that can be rendered in text, audio, or mixed mode

Suggested local Markdown assets:

- `prompts/generate_quiz.md`
- `prompts/evaluate_answer.md`
- `prompts/explain_answer.md`
- `skills/quiz_master.md`

Recommended rule:

- keep `Quizzo` prompts and skills local while they are tied to its game flow
- move only clearly reusable prompt fragments or skill rules into the shared LLM library
