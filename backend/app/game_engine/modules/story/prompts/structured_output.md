# Read a Story Structured Output

Return structured data only with:

- `title`
- `topic`
- `moods`
- `objects`
- `length`
- `story_text`
- `quiz_questions`

`moods` must be an array of 1 to 4 items.

Each quiz question must include:

- `prompt`
- `options`
- `correct_option_id`
- `explanation`

Each options array must contain exactly 4 items using ids `a`, `b`, `c`, and `d`.
