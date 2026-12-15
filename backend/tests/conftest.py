import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registers all models on Base.metadata)
from app.db.base import Base

# Integration tests should run against a dedicated Postgres database
# (e.g. TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/bernal_test).
# SQLite in-memory is only a fallback for machines without Postgres available.
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite://")


@pytest.fixture()
def db_session():
    if TEST_DATABASE_URL.startswith("sqlite"):
        # TestClient runs sync routes in a worker thread: share the single
        # in-memory connection across threads so API tests see the same data.
        engine = create_engine(
            TEST_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine)
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()
