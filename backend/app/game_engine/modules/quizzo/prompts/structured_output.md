# Quizzo Output Contract

Return quiz content in a structured format that can map cleanly to JSON.

Each quiz should include:

- `topic`
- `difficulty`
- `questions`

Each question should include:

- `prompt`
- `options`
- `correct_option_id`
- `explanation`

Each options list must contain exactly 4 items.
