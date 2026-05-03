# Puzzles Structured Output

Return structured data only with:

- `puzzles`

Notes:

- `puzzles` must contain exactly 8 items
- each puzzle item must include:
  - `puzzle_type`
  - `prompt`
  - `options`
  - `diagram_text`
  - `correct_option_id`
  - `solution`
- `options` must contain exactly 4 items using ids `a`, `b`, `c`, and `d`
- `diagram_text` may be null if no diagram is needed
- `correct_option_id` must match exactly one option id
- `solution` should explain how to solve the puzzle clearly
