Return structured data only with:

- `questions`

`questions` must be an array of exactly 10 items.

Each item in `questions` must contain:

- `question_type`
- `prompt`
- `options`
- `correct_option_id`
- `explanation`
- `visual_type`
- `visual_value`
- `visual_caption`

Each `options` array must contain exactly 4 items using ids `a`, `b`, `c`, and `d`.

Each `correct_option_id` must match exactly one of those option ids.

Each `visual_type` must be `none`.

`visual_value` and `visual_caption` must be null.
