from fastapi import APIRouter, Depends

from app.game_engine.modules.places.service import (
    answer_place_question,
    create_places_session,
    get_places_config,
    next_place_question,
)
from app.schemas.auth import SessionUser
from app.schemas.places import (
    PlaceAnswerRequest,
    PlaceAnswerResponse,
    PlaceNextRequest,
    PlacesConfigResponse,
    PlacesSessionCreateRequest,
    PlaceQuestionView,
)
from app.services.auth.service import get_current_user

router = APIRouter()


@router.get("/config", response_model=PlacesConfigResponse)
def get_config(current_user: SessionUser = Depends(get_current_user)) -> PlacesConfigResponse:
    return get_places_config()


@router.post("/sessions", response_model=PlaceQuestionView)
def create_session(
    payload: PlacesSessionCreateRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> PlaceQuestionView:
    return create_places_session(payload)


@router.post("/sessions/{session_id}/answer", response_model=PlaceAnswerResponse)
def answer_question(
    session_id: str,
    payload: PlaceAnswerRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> PlaceAnswerResponse:
    return answer_place_question(session_id, payload.option_id)


@router.post("/sessions/{session_id}/next", response_model=PlaceQuestionView)
def load_next_question(
    session_id: str,
    payload: PlaceNextRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> PlaceQuestionView:
    return next_place_question(session_id, payload.difficulty)
