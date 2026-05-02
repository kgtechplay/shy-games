# Read a Story

Prompt-driven story generation with a follow-up 5-question comprehension quiz.

Flow:

- choose a topic, mood, objects, and story length
- backend requests one child-safe story plus 5 questions from the LLM
- frontend shows the story first
- quiz runs one question at a time using the stored JSON
- answers are checked from the saved question set, not by a second model call
