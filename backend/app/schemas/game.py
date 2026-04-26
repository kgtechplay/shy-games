from pydantic import BaseModel

from app.schemas.auth import SessionUser


class GameItem(BaseModel):
    id: str
    name: str
    path: str
    tag: str
    accent: str
    description: str
    modes: list[str]
    status: str


class GameCatalogResponse(BaseModel):
    user: SessionUser
    games: list[GameItem]
