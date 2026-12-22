"""Database session factory. Repositories are the only layer allowed to
use sessions. No connection is opened at import time, so the base-setup
health endpoint works without PostgreSQL running."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _engine, _session_factory
    if _engine is None:
        _engine = create_engine(get_settings().database_url, future=True)
        _session_factory = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    return _engine


def init_db() -> None:
    """Create tables if missing (dev/MVP bootstrap; Alembic owns schema later).

    Called from the app lifespan, never at import time, so importing this
    module stays side-effect free and unit tests need no database.
    """
    from app.database.models import Base  # noqa: F401  (registers all models)

    Base.metadata.create_all(get_engine())


def get_db() -> Generator[Session, None, None]:
    get_engine()
    assert _session_factory is not None  # set by get_engine()
    db = _session_factory()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
