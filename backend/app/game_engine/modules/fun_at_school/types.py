from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

QuestionType = Literal["multiple_choice", "text"]


@dataclass
class StoredQuestion:
    id: str
    subject: str
    question_type: QuestionType
    prompt: str
    options: list[tuple[str, str]]
    correct_option_id: str | None
    correct_answer_text: str
    accepted_answers: list[str]
    explanation: str


@dataclass
class StoredPack:
    pack_id: str
    topic: str
    subject: str
    difficulty: str
    admin_prompt: str
    created_by: str
    published: bool  # True = Active (visible to players), False = Archived
    prompt_source: str
    questions: list[StoredQuestion]
    source_text: str = ""  # pasted text and/or extracted file text that was sent to the LLM
    source_label: str = ""  # e.g. "Pasted text + chapter4.pdf"
    learning_content: dict = field(default_factory=dict)
    learning_images: list[dict] = field(default_factory=list)


@dataclass
class PlayerAnswer:
    question_id: str
    raw_answer: str
    is_correct: bool


@dataclass
class StoredSession:
    session_id: str
    pack_id: str
    player_login_id: str
    player_display_name: str
    position: int = 0
    score: int = 0
    answers: list[PlayerAnswer] = field(default_factory=list)
    completed: bool = False
    result_emailed: bool = False
