Return structured data only with:

- `riddles`

`riddles` must be an array of exactly 8 items.

Each item in `riddles` must contain:

- `prompt`
- `options`
- `correct_option_id`
- `explanation`

Each `prompt` must be a short 2-4 line riddle.

Each `options` array must contain exactly 4 items using ids `a`, `b`, `c`, and `d`.

Each `correct_option_id` must match exactly one of those option ids.
