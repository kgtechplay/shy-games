# Shared LLM Library

This folder is for cross-game LLM infrastructure and reusable Markdown assets.

Recommended usage:

- `prompts/shared/` for reusable prompt fragments
- `skills/shared/` for reusable skill or behavior instructions

Store prompts in a game module by default. Move them here only when multiple games reuse the same instructions with minimal changes.

`client.py` builds the OpenAI client and the model parameters. GPT-6 models such as `gpt-6-luna` receive `reasoning_effort` from `OPENAI_REASONING_EFFORT` and do not receive `temperature`. Older chat models keep their default sampling settings.
