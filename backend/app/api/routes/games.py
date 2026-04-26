from fastapi import APIRouter, Depends

from app.schemas.auth import SessionUser
from app.schemas.game import GameCatalogResponse
from app.services.auth.service import get_current_user
from app.services.games.catalog import get_game_catalog

router = APIRouter()


@router.get("", response_model=GameCatalogResponse)
def list_games(current_user: SessionUser = Depends(get_current_user)) -> GameCatalogResponse:
    return GameCatalogResponse(user=current_user, games=get_game_catalog())
