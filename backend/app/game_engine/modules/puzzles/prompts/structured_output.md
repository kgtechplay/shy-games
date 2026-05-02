# Puzzles Structured Output

Return structured data only with:

- `puzzle_type`
- `prompt`
- `options`
- `diagram_text`
- `correct_option_id`
- `solution`

Notes:

- `options` must contain exactly 4 items using ids `a`, `b`, `c`, and `d`
- `diagram_text` may be null if no diagram is needed
- `correct_option_id` must match exactly one option id
- `solution` should explain how to solve the puzzle clearly
