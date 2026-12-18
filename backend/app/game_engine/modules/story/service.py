from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from fastapi import HTTPException, status
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.schemas.story import (
    StoryAnswerResponse,
    StoryConfigResponse,
    StoryCreateRequest,
    StoryQuizOption,
    StoryQuizQuestionView,
    StorySessionView,
    StoryStartQuizResponse,
)
from app.services.llm.client import completion_parameters, get_openai_client

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
SKILLS_DIR = Path(__file__).resolve().parent / "skills"

MOODS = [
    "Funny",
    "Action",
    "Mystery",
    "Scary-lite",
    "Magical",
    "Sports",
    "Friendship",
    "Science-fiction",
    "Puzzle",
    "Adventure",
    "Wholesome",
]

OBJECT_CHOICES = [
    "Cat",
    "Cricket bat",
    "Chocolate box",
    "Magic pencil",
    "Old map",
    "Robot",
    "Lost key",
    "Flying bicycle",
    "Talking parrot",
    "School bag",
    "Secret notebook",
    "Rainy day",
    "Time machine",
]

LENGTHS = ["small", "medium", "large"]
DEFAULT_LENGTH = "medium"

HARD_BLOCK_TERMS = {
    "sex",
    "sexual",
    "porn",
    "suicide",
    "self-harm",
    "self harm",
    "murder",
    "rape",
    "gore",
    "graphic violence",
    "torture",
    "fuck",
    "shit",
    "bitch",
    "asshole",
    "drug trafficking",
}


@dataclass
class StoryQuestion:
    prompt: str
    options: list[tuple[str, str]]
    correct_option_id: str
    explanation: str


@dataclass
class StorySession:
    session_id: str
    title: str
    topic: str
    moods: list[str]
    objects: list[str]
    length: str
    story_text: str
    questions: list[StoryQuestion]
    score: int
    position: int
    quiz_started: bool
    prompt_source: str


class LLMStoryQuizOption(BaseModel):
    id: Literal["a", "b", "c", "d"]
    text: str = Field(min_length=1, max_length=220)


class LLMStoryQuizQuestion(BaseModel):
    prompt: str = Field(min_length=1, max_length=320)
    options: list[LLMStoryQuizOption]
    correct_option_id: Literal["a", "b", "c", "d"]
    explanation: str = Field(min_length=1, max_length=500)


class LLMStoryPayload(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    topic: str = Field(min_length=1, max_length=100)
    moods: list[str] = Field(min_length=1, max_length=4)
    objects: list[str] = Field(min_length=1, max_length=8)
    length: str = Field(min_length=1, max_length=20)
    story_text: str = Field(min_length=1, max_length=12000)
    quiz_questions: list[LLMStoryQuizQuestion] = Field(default_factory=list)


_SESSIONS: dict[str, StorySession] = {}


def get_story_config() -> StoryConfigResponse:
    return StoryConfigResponse(
        moods=MOODS,
        objects=OBJECT_CHOICES,
        lengths=LENGTHS,
        default_length=DEFAULT_LENGTH,
    )


def create_story_session(payload: StoryCreateRequest) -> StorySessionView:
    normalized_payload = _normalize_story_payload(payload)
    _validate_story_inputs(normalized_payload)
    story = _generate_story_with_openai(normalized_payload)
    session_id = secrets.token_urlsafe(12)
    session = StorySession(
        session_id=session_id,
        title=story.title,
        topic=story.topic,
        moods=story.moods,
        objects=story.objects,
        length=story.length,
        story_text=story.story_text,
        questions=_normalize_story_questions(story.quiz_questions),
        score=0,
        position=0,
        quiz_started=False,
        prompt_source="openai",
    )
    _SESSIONS[session_id] = session
    return _to_story_session_view(session)


def start_story_quiz(session_id: str) -> StoryStartQuizResponse:
    session = _get_session(session_id)
    session.quiz_started = True
    session.position = 0
    session.score = 0
    return StoryStartQuizResponse(current_question=_to_story_question_view(session))


def answer_story_question(session_id: str, option_id: str) -> StoryAnswerResponse:
    session = _get_session(session_id)
    if not session.quiz_started:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Start the quiz before answering.")
    if session.position >= len(session.questions):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The story quiz is already complete.")

    question = session.questions[session.position]
    is_correct = option_id == question.correct_option_id
    if is_correct:
        session.score += 1
    session.position += 1
    completed = session.position >= len(session.questions)

    return StoryAnswerResponse(
        correct=is_correct,
        explanation=question.explanation,
        score=session.score,
        completed=completed,
        current_question=None if completed else _to_story_question_view(session),
    )


def _get_session(session_id: str) -> StorySession:
    session = _SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Story session not found.")
    return session


def _generate_story_with_openai(payload: StoryCreateRequest) -> LLMStoryPayload:
    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="OpenAI API key is missing.")

    client = get_openai_client()
    prompt = _build_story_prompt(payload)
    try:
        completion = client.beta.chat.completions.parse(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": "Generate the story and the 5 quiz questions now."},
            ],
            response_format=LLMStoryPayload,
            **completion_parameters(),
        )
    except (APIConnectionError, APITimeoutError, APIError, ValidationError, ValueError, IndexError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Story generation is temporarily unavailable. {exc}",
        ) from exc

    message = completion.choices[0].message
    parsed = message.parsed
    if parsed is None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Story generation did not return a structured response.",
        )

    _validate_safe_text(parsed.title)
    _validate_safe_text(parsed.story_text)
    for mood in parsed.moods:
        if mood not in MOODS:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Story generation returned an unsupported mood.",
            )
    for obj in parsed.objects:
        _validate_safe_text(obj)
    if len(parsed.objects) > 8:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Story generation returned too many objects.",
        )
    return parsed


def _build_story_prompt(payload: StoryCreateRequest) -> str:
    template = _read_markdown(PROMPTS_DIR / "generate_story.md")
    structure = _read_markdown(PROMPTS_DIR / "structured_output.md")
    guardrails = _read_markdown(SKILLS_DIR / "child_safe_story_rules.md")
    return (
        template.replace("{{topic}}", payload.topic)
        .replace("{{moods}}", ", ".join(payload.moods))
        .replace("{{objects}}", ", ".join(payload.objects))
        .replace("{{length}}", payload.length)
        + "\n\n"
        + structure
        + "\n\n"
        + guardrails
    )


def _validate_story_inputs(payload: StoryCreateRequest) -> None:
    _validate_safe_text(payload.topic)
    if not payload.moods:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Choose at least one mood.")
    for mood in payload.moods:
        if mood not in MOODS:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported mood.")
    if payload.length not in LENGTHS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported story length.")
    for item in payload.objects:
        _validate_safe_text(item)
        if len(item.strip()) > 60:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Custom objects should stay short.")


def _normalize_story_questions(items: list[LLMStoryQuizQuestion]) -> list[StoryQuestion]:
    if len(items) != 5:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The story response must include exactly 5 quiz questions.")

    normalized: list[StoryQuestion] = []
    seen_fingerprints: set[str] = set()
    for item in items:
        if len(item.options) != 4:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Each story quiz question must have 4 options.")
        option_ids = [option.id for option in item.options]
        if sorted(option_ids) != ["a", "b", "c", "d"]:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Story quiz options must use ids a, b, c, and d.")
        _validate_safe_text(item.prompt)
        _validate_safe_text(item.explanation)
        for option in item.options:
            _validate_safe_text(option.text)

        normalized_question = StoryQuestion(
            prompt=item.prompt.strip(),
            options=[(option.id, option.text.strip()) for option in item.options],
            correct_option_id=item.correct_option_id,
            explanation=item.explanation.strip(),
        )
        fingerprint = _fingerprint_story_question(normalized_question)
        if fingerprint in seen_fingerprints:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Story generation repeated a quiz question instead of giving five distinct ones.",
            )
        seen_fingerprints.add(fingerprint)
        normalized.append(normalized_question)
    return normalized


def _to_story_session_view(session: StorySession) -> StorySessionView:
    return StorySessionView(
        session_id=session.session_id,
        title=session.title,
        topic=session.topic,
        moods=session.moods,
        objects=session.objects,
        length=session.length,
        story_text=session.story_text,
        score=session.score,
        quiz_started=session.quiz_started,
        completed=session.quiz_started and session.position >= len(session.questions),
        current_question=_to_story_question_view(session) if session.quiz_started and session.position < len(session.questions) else None,
        prompt_source=session.prompt_source,
    )


def _normalize_story_payload(payload: StoryCreateRequest) -> StoryCreateRequest:
    normalized_moods = _dedupe_preserve_order([item.strip() for item in payload.moods if item.strip()])
    normalized_objects = _dedupe_preserve_order([item.strip() for item in payload.objects if item.strip()])
    if len(normalized_objects) > 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please keep the combined object list to 8 items or fewer.",
        )
    return StoryCreateRequest(
        topic=payload.topic.strip(),
        moods=normalized_moods,
        objects=normalized_objects,
        length=payload.length,
    )


def _to_story_question_view(session: StorySession) -> StoryQuizQuestionView:
    question = session.questions[session.position]
    return StoryQuizQuestionView(
        index=session.position + 1,
        total=len(session.questions),
        prompt=question.prompt,
        options=[StoryQuizOption(id=option_id, text=text) for option_id, text in question.options],
    )


def _validate_safe_text(text: str) -> None:
    lowered = _normalize_text(text)
    if any(term in lowered for term in HARD_BLOCK_TERMS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please choose or generate child-safe story content without adult, graphic, or otherwise unsuitable material.",
        )


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _fingerprint_story_question(question: StoryQuestion) -> str:
    correct_text = dict(question.options).get(question.correct_option_id, "")
    return " | ".join(
        [
            _normalize_text(question.prompt),
            _normalize_text(correct_text),
        ]
    )


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen = set()
    result: list[str] = []
    for item in items:
        key = item.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _read_markdown(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()
