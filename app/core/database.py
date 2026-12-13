from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings
from app.core.data_variant import attach_variant

engine = create_engine(settings.database_url, pool_pre_ping=True)
_SessionMaker = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def SessionLocal() -> Session:  # noqa: N802 — nombre histórico, se sigue llamando igual
    """Sesión atada a la fuente vigente (real o aumentada; ver app/core/data_variant.py)."""
    return attach_variant(_SessionMaker())


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
