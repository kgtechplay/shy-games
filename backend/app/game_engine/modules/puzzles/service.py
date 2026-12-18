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
from app.services.llm.client import completion_parameters, get_openai_client

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

DEFAULT_DIFFICULTY = 5
BATCH_SIZE = 8
REFILL_THRESHOLD = 2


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
    queued_puzzles: list[PuzzleRecord]
    seen_fingerprints: set[str]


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


class LLMPuzzleBatchPayload(BaseModel):
    puzzles: list[LLMPuzzlePayload] = Field(default_factory=list)


_SESSIONS: dict[str, PuzzleSession] = {}


def get_puzzles_config() -> PuzzlesConfigResponse:
    return PuzzlesConfigResponse(
        difficulty_min=1,
        difficulty_max=10,
        default_difficulty=DEFAULT_DIFFICULTY,
    )


def create_puzzle_session(payload: PuzzleSessionCreateRequest) -> PuzzleView:
    puzzles = _generate_puzzle_batch(payload.difficulty, excluded_fingerprints=set())
    current_puzzle, queued_puzzles = _split_batch(puzzles)
    session_id = secrets.token_urlsafe(12)
    session = PuzzleSession(
        session_id=session_id,
        difficulty=payload.difficulty,
        current_puzzle=current_puzzle,
        queued_puzzles=queued_puzzles,
        seen_fingerprints={_fingerprint_puzzle(current_puzzle)},
    )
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
    current_difficulty = session.difficulty
    next_difficulty = difficulty if difficulty is not None else session.difficulty
    session.difficulty = next_difficulty
    if difficulty is not None and difficulty != current_difficulty:
        excluded_fingerprints = session.seen_fingerprints | _queued_fingerprints(session.queued_puzzles)
        puzzles = _generate_puzzle_batch(next_difficulty, excluded_fingerprints=excluded_fingerprints)
        session.current_puzzle, session.queued_puzzles = _split_batch(puzzles)
    else:
        if len(session.queued_puzzles) <= REFILL_THRESHOLD:
            excluded_fingerprints = session.seen_fingerprints | _queued_fingerprints(session.queued_puzzles)
            refill = _generate_puzzle_batch(session.difficulty, excluded_fingerprints=excluded_fingerprints)
            session.queued_puzzles.extend(refill)
        if not session.queued_puzzles:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="No more puzzles are available right now.")
        session.current_puzzle = session.queued_puzzles.pop(0)
    session.seen_fingerprints.add(_fingerprint_puzzle(session.current_puzzle))
    return _to_puzzle_view(session)


def _get_session(session_id: str) -> PuzzleSession:
    session = _SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Puzzle session not found.")
    return session


def _generate_puzzle_batch(difficulty: int, excluded_fingerprints: set[str]) -> list[PuzzleRecord]:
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
                {"role": "user", "content": f"Generate {BATCH_SIZE} different puzzles now."},
            ],
            response_format=LLMPuzzleBatchPayload,
            **completion_parameters(),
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

    normalized = _normalize_puzzle_batch(parsed.puzzles, excluded_fingerprints)
    if not normalized:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Puzzle generation returned no usable new puzzles.",
        )
    return normalized


def _build_generation_prompt(difficulty: int, excluded_fingerprints: set[str]) -> str:
    template = _read_markdown(PROMPTS_DIR / "generate_puzzle.md")
    structure = _read_markdown(PROMPTS_DIR / "structured_output.md")
    exclusions = _format_exclusions(excluded_fingerprints)
    return (
        template.replace("{{difficulty}}", str(difficulty)).replace("{{excluded_puzzles}}", exclusions)
        + "\n\n"
        + structure
    )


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


def _normalize_puzzle_batch(items: list[LLMPuzzlePayload], excluded_fingerprints: set[str]) -> list[PuzzleRecord]:
    normalized: list[PuzzleRecord] = []
    seen_fingerprints = set(excluded_fingerprints)
    for item in items:
        if len(item.options) != 4:
            continue
        option_ids = [option.id.strip().lower() for option in item.options]
        if sorted(option_ids) != ["a", "b", "c", "d"]:
            continue
        correct_option_id = item.correct_option_id.strip().lower()
        if correct_option_id not in option_ids:
            continue
        record = PuzzleRecord(
            puzzle_type=item.puzzle_type.strip(),
            prompt=item.prompt.strip(),
            options=[(option.id.strip().lower(), option.text.strip()) for option in item.options],
            diagram_text=item.diagram_text.strip() if item.diagram_text else None,
            correct_option_id=correct_option_id,
            solution=item.solution.strip(),
            generation_source="openai",
        )
        fingerprint = _fingerprint_puzzle(record)
        if fingerprint in seen_fingerprints:
            continue
        seen_fingerprints.add(fingerprint)
        normalized.append(record)
    return normalized


def _split_batch(puzzles: list[PuzzleRecord]) -> tuple[PuzzleRecord, list[PuzzleRecord]]:
    if not puzzles:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="No puzzles were generated.")
    return puzzles[0], puzzles[1:]


def _fingerprint_puzzle(puzzle: PuzzleRecord) -> str:
    correct_text = dict(puzzle.options).get(puzzle.correct_option_id, "")
    return " | ".join(
        [
            puzzle.puzzle_type.strip().lower(),
            puzzle.prompt.strip().lower(),
            correct_text.strip().lower(),
        ]
    )


def _queued_fingerprints(puzzles: list[PuzzleRecord]) -> set[str]:
    return {_fingerprint_puzzle(puzzle) for puzzle in puzzles}


def _format_exclusions(excluded_fingerprints: set[str]) -> str:
    if not excluded_fingerprints:
        return "- none yet"
    return "\n".join(f"- {item}" for item in sorted(excluded_fingerprints))
