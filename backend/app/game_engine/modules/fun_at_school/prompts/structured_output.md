Return structured data only.

Each question must include:
- subject
- question_type: multiple_choice or text
- prompt
- options (required for multiple_choice, empty for text)
- correct_option_id (required for multiple_choice)
- correct_answer_text (required for text, helpful for multiple_choice display too)
- accepted_answers (for text questions)
- explanation

Match the requested counts of multiple-choice and text questions as closely as possible.

When learning content is requested, also return learning_content with title, introduction, sections, and key_points.
