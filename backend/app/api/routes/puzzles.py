from fastapi import APIRouter, Depends

from app.game_engine.modules.puzzles.service import (
    answer_puzzle,
    create_puzzle_session,
    get_puzzles_config,
    next_puzzle,
)
from app.schemas.auth import SessionUser
from app.schemas.puzzles import (
    PuzzleAnswerRequest,
    PuzzleAnswerResponse,
    PuzzlesConfigResponse,
    PuzzleSessionCreateRequest,
    PuzzleSessionNextRequest,
    PuzzleView,
)
from app.services.auth.service import get_current_user

router = APIRouter()


@router.get("/config", response_model=PuzzlesConfigResponse)
def get_config(current_user: SessionUser = Depends(get_current_user)) -> PuzzlesConfigResponse:
    return get_puzzles_config()


@router.post("/sessions", response_model=PuzzleView)
def create_session(
    payload: PuzzleSessionCreateRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> PuzzleView:
    return create_puzzle_session(payload)


@router.post("/sessions/{session_id}/answer", response_model=PuzzleAnswerResponse)
def submit_answer(
    session_id: str,
    payload: PuzzleAnswerRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> PuzzleAnswerResponse:
    return answer_puzzle(session_id, payload.option_id)


@router.post("/sessions/{session_id}/next", response_model=PuzzleView)
def next_session_puzzle(
    session_id: str,
    payload: PuzzleSessionNextRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> PuzzleView:
    return next_puzzle(session_id, payload.difficulty)
