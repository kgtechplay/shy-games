from fastapi import APIRouter, Depends

from app.game_engine.modules.fun_at_school import service as fun_school_service
from app.schemas.auth import SessionUser
from app.schemas.fun_at_school import (
    FunAtSchoolAnswerRequest,
    FunAtSchoolAnswerResponse,
    FunAtSchoolConfigResponse,
    FunAtSchoolLearnResponse,
    FunAtSchoolRoundResult,
    FunAtSchoolSessionCreateRequest,
    FunAtSchoolSessionView,
)
from app.services.auth.service import get_current_user

router = APIRouter()


@router.get("/config", response_model=FunAtSchoolConfigResponse)
def get_config(current_user: SessionUser = Depends(get_current_user)) -> FunAtSchoolConfigResponse:
    return fun_school_service.get_fun_at_school_config()


@router.get("/packs/{pack_id}/learn", response_model=FunAtSchoolLearnResponse)
def get_learning_content(
    pack_id: str,
    current_user: SessionUser = Depends(get_current_user),
) -> FunAtSchoolLearnResponse:
    return fun_school_service.get_learning_content(pack_id)


@router.post("/sessions", response_model=FunAtSchoolSessionView)
def create_session(
    payload: FunAtSchoolSessionCreateRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> FunAtSchoolSessionView:
    return fun_school_service.create_session(payload.pack_id, current_user)


@router.post("/sessions/{session_id}/answer", response_model=FunAtSchoolAnswerResponse)
def submit_answer(
    session_id: str,
    payload: FunAtSchoolAnswerRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> FunAtSchoolAnswerResponse:
    return fun_school_service.submit_answer(session_id, payload.answer)


@router.post("/sessions/{session_id}/finish", response_model=FunAtSchoolRoundResult)
def finish_round(
    session_id: str,
    current_user: SessionUser = Depends(get_current_user),
) -> FunAtSchoolRoundResult:
    return fun_school_service.finish_round(session_id)
