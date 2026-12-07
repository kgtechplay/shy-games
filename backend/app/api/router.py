from fastapi import APIRouter

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.email import router as email_router
from app.api.routes.fun_at_school import router as fun_at_school_router
from app.api.routes.games import router as games_router
from app.api.routes.health import router as health_router
from app.api.routes.places import router as places_router
from app.api.routes.puzzles import router as puzzles_router
from app.api.routes.quizzo import router as quizzo_router
from app.api.routes.riddles import router as riddles_router
from app.api.routes.story import router as story_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(admin_router, prefix="/admin", tags=["admin"])
api_router.include_router(email_router, prefix="/email", tags=["email"])
api_router.include_router(games_router, prefix="/games", tags=["games"])
api_router.include_router(fun_at_school_router, prefix="/games/fun-at-school", tags=["fun-at-school"])
api_router.include_router(places_router, prefix="/games/places", tags=["places"])
api_router.include_router(puzzles_router, prefix="/games/puzzles", tags=["puzzles"])
api_router.include_router(quizzo_router, prefix="/games/quizzo", tags=["quizzo"])
api_router.include_router(riddles_router, prefix="/games/riddles", tags=["riddles"])
api_router.include_router(story_router, prefix="/games/story", tags=["story"])
