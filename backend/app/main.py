from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.db.bootstrap import ensure_supabase_bootstrap
from app.services.auth.accounts import hosted_reserved_login_ids, local_reserved_login_ids

settings = get_settings()


def _assert_account_namespaces_are_separate() -> None:
    overlap = local_reserved_login_ids(settings) & hosted_reserved_login_ids(settings)
    if overlap:
        raise RuntimeError(
            "Local and hosted bootstrap login IDs must be different to protect data integrity. "
            f"Overlapping IDs: {', '.join(sorted(overlap))}"
        )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _assert_account_namespaces_are_separate()
    if settings.uses_supabase:
        ensure_supabase_bootstrap()
    yield


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/")
def root() -> dict[str, str]:
    return {
        "message": f"{settings.app_name} is running.",
        "app_env": settings.app_env,
        "storage_backend": settings.resolved_storage_backend,
    }
