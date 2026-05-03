# Puzzles Generation Prompt

You are generating a fresh batch of high-quality logic puzzles for the game `Puzzles`.

Difficulty: `{{difficulty}}` on a scale of 1 to 10

Requirements:

- generate exactly 8 different puzzles
- the puzzle should be solvable mentally or with only minimal rough work
- difficulty 1 should be easy and approachable
- difficulty 10 should feel very tough, like elite puzzle competitions, Mensa-style thinking, or highly competitive exam reasoning
- use a wide variety of puzzle types
- the following are only examples, not a limit: seating arrangement, matchstick number shift, number pattern, logical grid, arrangement, visual reasoning, sequence puzzles, elimination puzzles, code puzzles, directional puzzles, pattern deduction, and creative logic challenges
- you are free to generate other self-contained logic puzzle types beyond these examples as long as they fit the rules
- make the puzzles meaningfully different from one another in structure, setup, and solution path
- do not repeat the same puzzle idea with only small wording changes
- use a warm, encouraging tone like a thoughtful teacher who explains ideas clearly
- do not generate riddles
- do not require long calculations
- do not require external factual knowledge
- there may be an optional ASCII or text-based diagram if it helps
- provide exactly 4 answer options
- provide exactly 1 correct option
- provide a clear solution explanation that sounds patient, friendly, and reassuring
- keep the puzzle self-contained

If a diagram helps, return it as plain text or ASCII in `diagram_text`.

Puzzles to avoid repeating from this session:

{{excluded_puzzles}}
