from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, status
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.schemas.riddles import (
    RiddleAnswerResponse,
    RiddleOption,
    RiddlesConfigResponse,
    RiddleSessionCreateRequest,
    RiddleView,
)
from app.services.llm.client import get_openai_client

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

DEFAULT_DIFFICULTY = 3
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
class RiddleRecord:
    prompt: str
    options: list[tuple[str, str]]
    correct_option_id: str
    explanation: str
    generation_source: str


@dataclass
class RiddleSession:
    session_id: str
    difficulty: int
    current_riddle: RiddleRecord


class LLMRiddleOption(BaseModel):
    id: str = Field(min_length=1, max_length=1)
    text: str = Field(min_length=1, max_length=160)


class LLMRiddlePayload(BaseModel):
    prompt: str = Field(min_length=1, max_length=280)
    options: list[LLMRiddleOption]
    correct_option_id: str = Field(min_length=1, max_length=1)
    explanation: str = Field(min_length=1, max_length=400)


_SESSIONS: dict[str, RiddleSession] = {}


def get_riddles_config() -> RiddlesConfigResponse:
    return RiddlesConfigResponse(
        difficulty_min=1,
        difficulty_max=5,
        default_difficulty=DEFAULT_DIFFICULTY,
    )


def create_riddle_session(payload: RiddleSessionCreateRequest) -> RiddleView:
    record = _generate_riddle(payload.difficulty)
    session_id = secrets.token_urlsafe(12)
    session = RiddleSession(session_id=session_id, difficulty=payload.difficulty, current_riddle=record)
    _SESSIONS[session_id] = session
    return _to_riddle_view(session)


def answer_riddle(session_id: str, option_id: str) -> RiddleAnswerResponse:
    session = _get_session(session_id)
    record = session.current_riddle
    correct_text = dict(record.options)[record.correct_option_id]
    return RiddleAnswerResponse(
        correct=option_id == record.correct_option_id,
        explanation=record.explanation,
        expected_answer=correct_text,
    )


def next_riddle(session_id: str, difficulty: int | None) -> RiddleView:
    session = _get_session(session_id)
    next_difficulty = difficulty if difficulty is not None else session.difficulty
    session.difficulty = next_difficulty
    session.current_riddle = _generate_riddle(next_difficulty)
    return _to_riddle_view(session)


def _get_session(session_id: str) -> RiddleSession:
    session = _SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Riddle session not found.")
    return session


def _generate_riddle(difficulty: int) -> RiddleRecord:
    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="OpenAI API key is missing.")

    client = get_openai_client()
    prompt = _build_generation_prompt(difficulty)

    try:
        completion = client.beta.chat.completions.parse(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": "Generate one riddle now."},
            ],
            response_format=LLMRiddlePayload,
            temperature=0.9,
        )
    except (APIConnectionError, APITimeoutError, APIError, ValidationError, ValueError, IndexError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Riddle generation is temporarily unavailable. {exc}",
        ) from exc

    message = completion.choices[0].message
    parsed = message.parsed
    if parsed is None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Riddle generation did not return a structured response.",
        )

    _validate_riddle_payload(parsed)
    return RiddleRecord(
        prompt=parsed.prompt.strip(),
        options=[(item.id.strip(), item.text.strip()) for item in parsed.options],
        correct_option_id=parsed.correct_option_id.strip(),
        explanation=parsed.explanation.strip(),
        generation_source="openai",
    )


def _validate_riddle_payload(payload: LLMRiddlePayload) -> None:
    _validate_safe_text(payload.prompt)
    _validate_safe_text(payload.explanation)
    if len(payload.options) != 4:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Each riddle must have exactly 4 options.")
    option_ids = [item.id.strip().lower() for item in payload.options]
    if sorted(option_ids) != ["a", "b", "c", "d"]:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Riddle options must use ids a, b, c, and d.")
    if payload.correct_option_id.strip().lower() not in {"a", "b", "c", "d"}:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Riddle must have one correct option id.")
    if len(payload.prompt.strip().splitlines()) > 4:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Riddle prompt must stay short.")
    for item in payload.options:
        _validate_safe_text(item.text)


def _build_generation_prompt(difficulty: int) -> str:
    template = _read_markdown(PROMPTS_DIR / "generate_riddle.md")
    structure = _read_markdown(PROMPTS_DIR / "structured_output.md")
    return template.replace("{{difficulty}}", str(difficulty)) + "\n\n" + structure


def _to_riddle_view(session: RiddleSession) -> RiddleView:
    record = session.current_riddle
    return RiddleView(
        session_id=session.session_id,
        difficulty=session.difficulty,
        prompt=record.prompt,
        options=[RiddleOption(id=option_id, text=text) for option_id, text in record.options],
        prompt_source=record.generation_source,
    )


def _validate_safe_text(text: str) -> None:
    lowered = _normalize_text(text)
    if any(term in lowered for term in HARD_BLOCK_TERMS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please generate child-safe riddles without adult, graphic, political, or otherwise unsuitable content.",
        )


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _read_markdown(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()
