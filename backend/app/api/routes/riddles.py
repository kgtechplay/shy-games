from fastapi import APIRouter, Depends

from app.game_engine.modules.riddles.service import (
    answer_riddle,
    create_riddle_session,
    get_riddles_config,
    next_riddle,
)
from app.schemas.auth import SessionUser
from app.schemas.riddles import (
    RiddleAnswerRequest,
    RiddleAnswerResponse,
    RiddleNextRequest,
    RiddlesConfigResponse,
    RiddleSessionCreateRequest,
    RiddleView,
)
from app.services.auth.service import get_current_user

router = APIRouter()


@router.get("/config", response_model=RiddlesConfigResponse)
def get_config(current_user: SessionUser = Depends(get_current_user)) -> RiddlesConfigResponse:
    return get_riddles_config()


@router.post("/sessions", response_model=RiddleView)
def create_session(
    payload: RiddleSessionCreateRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> RiddleView:
    return create_riddle_session(payload)


@router.post("/sessions/{session_id}/answer", response_model=RiddleAnswerResponse)
def answer_question(
    session_id: str,
    payload: RiddleAnswerRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> RiddleAnswerResponse:
    return answer_riddle(session_id, payload.option_id)


@router.post("/sessions/{session_id}/next", response_model=RiddleView)
def load_next_riddle(
    session_id: str,
    payload: RiddleNextRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> RiddleView:
    return next_riddle(session_id, payload.difficulty)
