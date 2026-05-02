from fastapi import APIRouter, Depends

from app.game_engine.modules.story.service import (
    answer_story_question,
    create_story_session,
    get_story_config,
    start_story_quiz,
)
from app.schemas.auth import SessionUser
from app.schemas.story import (
    StoryAnswerRequest,
    StoryAnswerResponse,
    StoryConfigResponse,
    StoryCreateRequest,
    StorySessionView,
    StoryStartQuizResponse,
)
from app.services.auth.service import get_current_user

router = APIRouter()


@router.get("/config", response_model=StoryConfigResponse)
def get_config(current_user: SessionUser = Depends(get_current_user)) -> StoryConfigResponse:
    return get_story_config()


@router.post("/sessions", response_model=StorySessionView)
def create_session(
    payload: StoryCreateRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> StorySessionView:
    return create_story_session(payload)


@router.post("/sessions/{session_id}/start-quiz", response_model=StoryStartQuizResponse)
def start_quiz(
    session_id: str,
    current_user: SessionUser = Depends(get_current_user),
) -> StoryStartQuizResponse:
    return start_story_quiz(session_id)


@router.post("/sessions/{session_id}/answer", response_model=StoryAnswerResponse)
def answer_question(
    session_id: str,
    payload: StoryAnswerRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> StoryAnswerResponse:
    return answer_story_question(session_id, payload.option_id)
