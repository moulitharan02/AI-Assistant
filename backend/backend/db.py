from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.config import settings


engine: Engine = create_engine(
    settings.focusai_db_url,
    echo=False,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if settings.focusai_db_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(engine, expire_on_commit=False, class_=Session)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

