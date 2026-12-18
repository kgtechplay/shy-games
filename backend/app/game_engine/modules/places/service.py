from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, status
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.schemas.places import (
    PlaceAnswerResponse,
    PlaceOption,
    PlacesConfigResponse,
    PlacesSessionCreateRequest,
    PlaceQuestionView,
)
from app.services.llm.client import completion_parameters, get_openai_client

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

DEFAULT_DIFFICULTY = 3
BATCH_SIZE = 10
REFILL_THRESHOLD = 3
QUESTION_TYPES = [
    "Capital of a country",
    "Capital of a state",
    "Recognize a landmark from a text clue",
    "Match a famous place to its city or country",
]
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
    "politics",
}


@dataclass
class PlaceQuestionRecord:
    question_type: str
    prompt: str
    options: list[tuple[str, str]]
    correct_option_id: str
    explanation: str
    visual_type: str | None
    visual_value: str | None
    visual_caption: str | None
    generation_source: str


@dataclass
class PlaceSession:
    session_id: str
    difficulty: int
    current_question: PlaceQuestionRecord
    queued_questions: list[PlaceQuestionRecord]
    seen_fingerprints: set[str]


class LLMPlaceOption(BaseModel):
    id: str = Field(min_length=1, max_length=1)
    text: str = Field(min_length=1, max_length=220)


class LLMPlacePayload(BaseModel):
    question_type: str = Field(min_length=1, max_length=80)
    prompt: str = Field(min_length=1, max_length=280)
    options: list[LLMPlaceOption]
    correct_option_id: str = Field(min_length=1, max_length=1)
    explanation: str = Field(min_length=1, max_length=400)
    visual_type: str | None = Field(default=None, max_length=40)
    visual_value: str | None = Field(default=None, max_length=160)
    visual_caption: str | None = Field(default=None, max_length=120)


class LLMPlacesBatchPayload(BaseModel):
    questions: list[LLMPlacePayload] = Field(default_factory=list)


_SESSIONS: dict[str, PlaceSession] = {}


def get_places_config() -> PlacesConfigResponse:
    return PlacesConfigResponse(
        difficulty_min=1,
        difficulty_max=5,
        default_difficulty=DEFAULT_DIFFICULTY,
        question_types=QUESTION_TYPES,
    )


def create_places_session(payload: PlacesSessionCreateRequest) -> PlaceQuestionView:
    questions = _generate_place_question_batch(payload.difficulty, excluded_fingerprints=set())
    current_question, queued_questions = _split_batch(questions)
    seen_fingerprints = {_fingerprint_question(current_question)}
    session_id = secrets.token_urlsafe(12)
    session = PlaceSession(
        session_id=session_id,
        difficulty=payload.difficulty,
        current_question=current_question,
        queued_questions=queued_questions,
        seen_fingerprints=seen_fingerprints,
    )
    _SESSIONS[session_id] = session
    return _to_question_view(session)


def answer_place_question(session_id: str, option_id: str) -> PlaceAnswerResponse:
    session = _get_session(session_id)
    question = session.current_question
    correct_text = dict(question.options)[question.correct_option_id]
    return PlaceAnswerResponse(
        correct=option_id == question.correct_option_id,
        explanation=question.explanation,
        expected_answer=correct_text,
    )


def next_place_question(session_id: str, difficulty: int | None) -> PlaceQuestionView:
    session = _get_session(session_id)
    next_difficulty = difficulty if difficulty is not None else session.difficulty
    if next_difficulty != session.difficulty:
        excluded_fingerprints = session.seen_fingerprints | _queued_fingerprints(session.queued_questions)
        questions = _generate_place_question_batch(next_difficulty, excluded_fingerprints=excluded_fingerprints)
        session.difficulty = next_difficulty
        session.current_question, session.queued_questions = _split_batch(questions)
    else:
        if len(session.queued_questions) <= REFILL_THRESHOLD:
            excluded_fingerprints = session.seen_fingerprints | _queued_fingerprints(session.queued_questions)
            refill = _generate_place_question_batch(session.difficulty, excluded_fingerprints=excluded_fingerprints)
            session.queued_questions.extend(refill)
        if not session.queued_questions:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="No more places questions are available right now.")
        session.current_question = session.queued_questions.pop(0)

    session.seen_fingerprints.add(_fingerprint_question(session.current_question))
    return _to_question_view(session)


def _get_session(session_id: str) -> PlaceSession:
    session = _SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Places session not found.")
    return session


def _generate_place_question_batch(difficulty: int, excluded_fingerprints: set[str]) -> list[PlaceQuestionRecord]:
    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="OpenAI API key is missing.")

    client = get_openai_client()
    prompt = _build_generation_prompt(difficulty, excluded_fingerprints)

    try:
        completion = client.beta.chat.completions.parse(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": f"Generate {BATCH_SIZE} different places questions now."},
            ],
            response_format=LLMPlacesBatchPayload,
            **completion_parameters(),
        )
    except (APIConnectionError, APITimeoutError, APIError, ValidationError, ValueError, IndexError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Places question generation is temporarily unavailable. {exc}",
        ) from exc

    message = completion.choices[0].message
    parsed = message.parsed
    if parsed is None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Places question generation did not return a structured response.",
        )

    normalized = _normalize_place_batch(parsed.questions, excluded_fingerprints)
    if not normalized:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Places question generation returned no usable new questions.",
        )
    return normalized


def _validate_place_payload(payload: LLMPlacePayload) -> None:
    _validate_safe_text(payload.question_type)
    _validate_safe_text(payload.prompt)
    _validate_safe_text(payload.explanation)
    if len(payload.options) != 4:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Each places question must have exactly 4 options.")
    option_ids = [item.id.strip().lower() for item in payload.options]
    if sorted(option_ids) != ["a", "b", "c", "d"]:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Places options must use ids a, b, c, and d.")
    if payload.correct_option_id.strip().lower() not in {"a", "b", "c", "d"}:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Places question must have one correct option id.")
    if payload.visual_type and payload.visual_type != "none":
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Places questions must be answerable without any image or visual clue.",
        )
    for item in payload.options:
        _validate_safe_text(item.text)
    if payload.visual_caption or payload.visual_value:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Places questions should not include visual-only clue fields.",
        )


def _build_generation_prompt(difficulty: int, excluded_fingerprints: set[str]) -> str:
    template = _read_markdown(PROMPTS_DIR / "generate_places_question.md")
    structure = _read_markdown(PROMPTS_DIR / "structured_output.md")
    exclusions = _format_exclusions(excluded_fingerprints)
    return (
        template.replace("{{difficulty}}", str(difficulty)).replace("{{excluded_questions}}", exclusions)
        + "\n\n"
        + structure
    )


def _to_question_view(session: PlaceSession) -> PlaceQuestionView:
    question = session.current_question
    return PlaceQuestionView(
        session_id=session.session_id,
        difficulty=session.difficulty,
        question_type=question.question_type,
        prompt=question.prompt,
        options=[PlaceOption(id=option_id, text=text) for option_id, text in question.options],
        visual_type=question.visual_type,
        visual_value=question.visual_value,
        visual_caption=question.visual_caption,
        prompt_source=question.generation_source,
    )


def _normalize_place_batch(items: list[LLMPlacePayload], excluded_fingerprints: set[str]) -> list[PlaceQuestionRecord]:
    normalized: list[PlaceQuestionRecord] = []
    seen_in_batch = set(excluded_fingerprints)

    for item in items:
        _validate_place_payload(item)
        record = PlaceQuestionRecord(
            question_type=item.question_type.strip(),
            prompt=item.prompt.strip(),
            options=[(option.id.strip(), option.text.strip()) for option in item.options],
            correct_option_id=item.correct_option_id.strip(),
            explanation=item.explanation.strip(),
            visual_type=item.visual_type.strip() if item.visual_type else None,
            visual_value=item.visual_value.strip() if item.visual_value else None,
            visual_caption=item.visual_caption.strip() if item.visual_caption else None,
            generation_source="openai",
        )
        fingerprint = _fingerprint_question(record)
        if fingerprint in seen_in_batch:
            continue
        seen_in_batch.add(fingerprint)
        normalized.append(record)

    return normalized


def _split_batch(questions: list[PlaceQuestionRecord]) -> tuple[PlaceQuestionRecord, list[PlaceQuestionRecord]]:
    if not questions:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="No places questions were generated.")
    return questions[0], questions[1:]


def _fingerprint_question(question: PlaceQuestionRecord) -> str:
    correct_text = dict(question.options).get(question.correct_option_id, "")
    key = " | ".join(
        [
            question.question_type.strip().lower(),
            correct_text.strip().lower(),
            (question.visual_value or "").strip().lower(),
            question.prompt.strip().lower(),
        ]
    )
    return _normalize_text(key)


def _queued_fingerprints(questions: list[PlaceQuestionRecord]) -> set[str]:
    return {_fingerprint_question(question) for question in questions}


def _format_exclusions(excluded_fingerprints: set[str]) -> str:
    if not excluded_fingerprints:
        return "None yet."
    items = sorted(excluded_fingerprints)
    return "\n".join(f"- {item}" for item in items[-20:])


def _validate_safe_text(text: str) -> None:
    lowered = _normalize_text(text)
    if any(term in lowered for term in HARD_BLOCK_TERMS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please generate child-safe places questions without adult, graphic, political, or otherwise unsuitable content.",
        )


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _read_markdown(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()
