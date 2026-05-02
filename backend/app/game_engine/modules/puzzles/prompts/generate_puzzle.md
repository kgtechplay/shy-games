# Puzzles Generation Prompt

You are generating one high-quality logic puzzle for the game `Puzzles`.

Difficulty: `{{difficulty}}` on a scale of 1 to 10

Requirements:

- the puzzle should be solvable mentally or with only minimal rough work
- difficulty 1 should be easy and approachable
- difficulty 10 should feel very tough, like elite puzzle competitions, Mensa-style thinking, or highly competitive exam reasoning
- use a variety of puzzle types such as seating arrangement, matchstick number shift, number pattern, logical grid, arrangement, or visual reasoning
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
