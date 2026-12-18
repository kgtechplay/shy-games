from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_ENGINE: Engine | None = None
_SESSION_FACTORY: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _ENGINE
    settings = get_settings()
    if not settings.uses_supabase:
        raise RuntimeError("Database engine is only available when STORAGE_BACKEND resolves to supabase.")

    if _ENGINE is None:
        _ENGINE = create_engine(
            settings.effective_database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            # Supabase port 6543 is a transaction pooler. Named prepared statements
            # from psycopg collide across pooled connections, so leave them off.
            connect_args={"prepare_threshold": None},
        )
    return _ENGINE


def get_session_factory() -> sessionmaker[Session]:
    global _SESSION_FACTORY
    if _SESSION_FACTORY is None:
        _SESSION_FACTORY = sessionmaker(bind=get_engine(), autoflush=False, autocommit=False)
    return _SESSION_FACTORY


@contextmanager
def session_scope() -> Iterator[Session]:
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
