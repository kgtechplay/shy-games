# Puzzles Answer Evaluation Prompt

You are evaluating a user's answer to a puzzle.

Puzzle type: `{{puzzle_type}}`
Puzzle prompt:
{{puzzle_prompt}}

Diagram:
{{diagram_text}}

Expected answer:
{{answer_key}}

Official solution:
{{solution}}

User answer:
{{user_answer}}

Rules:

- decide whether the user's answer is correct
- allow equivalent wording when the meaning matches the expected answer
- respond with a short explanation
- if the answer is wrong, explain the correct reasoning clearly
- include the expected answer so the UI can show it when needed
