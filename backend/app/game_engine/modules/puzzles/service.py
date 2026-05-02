from __future__ import annotations

import secrets
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, status
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.schemas.puzzles import (
    PuzzleAnswerResponse,
    PuzzleOption,
    PuzzlesConfigResponse,
    PuzzleSessionCreateRequest,
    PuzzleView,
)
from app.services.llm.client import get_openai_client

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

DEFAULT_DIFFICULTY = 5
PUZZLE_TYPES = [
    "Seating Arrangement",
    "Matchstick Number Shift",
    "Logical Grid",
    "Visual Pattern",
    "Number Pattern",
    "Time and Sequence",
]


@dataclass
class PuzzleRecord:
    puzzle_type: str
    prompt: str
    options: list[tuple[str, str]]
    diagram_text: str | None
    correct_option_id: str
    solution: str
    generation_source: str


@dataclass
class PuzzleSession:
    session_id: str
    difficulty: int
    current_puzzle: PuzzleRecord


class LLMPuzzleOption(BaseModel):
    id: str = Field(min_length=1, max_length=1)
    text: str = Field(min_length=1, max_length=220)


class LLMPuzzlePayload(BaseModel):
    puzzle_type: str = Field(min_length=1, max_length=80)
    prompt: str = Field(min_length=1, max_length=800)
    options: list[LLMPuzzleOption]
    diagram_text: str | None = Field(default=None, max_length=1200)
    correct_option_id: str = Field(min_length=1, max_length=1)
    solution: str = Field(min_length=1, max_length=1200)


_SESSIONS: dict[str, PuzzleSession] = {}


def get_puzzles_config() -> PuzzlesConfigResponse:
    return PuzzlesConfigResponse(
        difficulty_min=1,
        difficulty_max=10,
        default_difficulty=DEFAULT_DIFFICULTY,
        puzzle_types=PUZZLE_TYPES,
    )


def create_puzzle_session(payload: PuzzleSessionCreateRequest) -> PuzzleView:
    puzzle = _generate_puzzle(payload.difficulty)
    session_id = secrets.token_urlsafe(12)
    session = PuzzleSession(session_id=session_id, difficulty=payload.difficulty, current_puzzle=puzzle)
    _SESSIONS[session_id] = session
    return _to_puzzle_view(session)


def answer_puzzle(session_id: str, option_id: str) -> PuzzleAnswerResponse:
    session = _get_session(session_id)
    puzzle = session.current_puzzle
    options_map = dict(puzzle.options)
    correct_option_text = options_map.get(puzzle.correct_option_id, "")
    return PuzzleAnswerResponse(
        correct=option_id.strip().lower() == puzzle.correct_option_id.lower(),
        explanation=puzzle.solution,
        expected_answer=correct_option_text or None,
    )


def next_puzzle(session_id: str, difficulty: int | None) -> PuzzleView:
    session = _get_session(session_id)
    next_difficulty = difficulty if difficulty is not None else session.difficulty
    session.difficulty = next_difficulty
    session.current_puzzle = _generate_puzzle(next_difficulty)
    return _to_puzzle_view(session)


def _get_session(session_id: str) -> PuzzleSession:
    session = _SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Puzzle session not found.")
    return session


def _generate_puzzle(difficulty: int) -> PuzzleRecord:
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
                {"role": "user", "content": "Generate one puzzle now."},
            ],
            response_format=LLMPuzzlePayload,
            temperature=0.95,
        )
    except (APIConnectionError, APITimeoutError, APIError, ValidationError, ValueError, IndexError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Puzzle generation is temporarily unavailable. {exc}",
        ) from exc

    message = completion.choices[0].message
    parsed = message.parsed
    if parsed is None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Puzzle generation did not return a structured response.",
        )

    return PuzzleRecord(
        puzzle_type=parsed.puzzle_type.strip(),
        prompt=parsed.prompt.strip(),
        options=[(option.id.strip(), option.text.strip()) for option in parsed.options],
        diagram_text=parsed.diagram_text.strip() if parsed.diagram_text else None,
        correct_option_id=parsed.correct_option_id.strip(),
        solution=parsed.solution.strip(),
        generation_source="openai",
    )


def _build_generation_prompt(difficulty: int) -> str:
    template = _read_markdown(PROMPTS_DIR / "generate_puzzle.md")
    structure = _read_markdown(PROMPTS_DIR / "structured_output.md")
    return template.replace("{{difficulty}}", str(difficulty)) + "\n\n" + structure


def _to_puzzle_view(session: PuzzleSession) -> PuzzleView:
    puzzle = session.current_puzzle
    return PuzzleView(
        session_id=session.session_id,
        difficulty=session.difficulty,
        puzzle_type=puzzle.puzzle_type,
        prompt=puzzle.prompt,
        options=[PuzzleOption(id=option_id, text=text) for option_id, text in puzzle.options],
        diagram_text=puzzle.diagram_text,
        prompt_source=puzzle.generation_source,
    )


def _read_markdown(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()
