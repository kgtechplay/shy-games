# Quizzo

`Quizzo` is a topic-based quiz game powered by an LLM.

It should support:

- question prompts in text, audio, or both
- answer options in text, audio, or both
- typed, selected, or spoken answers
- age-appropriate question wording
- topic and difficulty selection

Recommended mode options:

- text only
- audio only
- text plus audio

Suggested local structure:

```text
quizzo/
|-- api/
|-- components/
|-- pages/
|-- prompts/
|-- skills/
`-- state/
```

Store `Quizzo`-specific prompt and skill Markdown files here by default. Only extract content to a shared backend library when multiple games reuse the same instructions.
