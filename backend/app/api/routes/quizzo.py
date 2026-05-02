from fastapi import APIRouter, Depends

from app.game_engine.modules.quizzo.service import (
    answer_quizzo_question,
    create_quizzo_session,
    get_quizzo_config,
)
from app.schemas.auth import SessionUser
from app.schemas.quizzo import (
    QuizzoAnswerRequest,
    QuizzoAnswerResponse,
    QuizzoConfigResponse,
    QuizzoSessionCreateRequest,
    QuizzoSessionView,
)
from app.services.auth.service import get_current_user

router = APIRouter()


@router.get("/config", response_model=QuizzoConfigResponse)
def get_config(current_user: SessionUser = Depends(get_current_user)) -> QuizzoConfigResponse:
    return get_quizzo_config()


@router.post("/sessions", response_model=QuizzoSessionView)
def create_session(
    payload: QuizzoSessionCreateRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> QuizzoSessionView:
    return create_quizzo_session(payload)


@router.post("/sessions/{session_id}/answer", response_model=QuizzoAnswerResponse)
def answer_question(
    session_id: str,
    payload: QuizzoAnswerRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> QuizzoAnswerResponse:
    return answer_quizzo_question(session_id, payload.option_id)
