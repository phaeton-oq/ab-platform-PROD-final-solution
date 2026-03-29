from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app import main as app_main
from app.api import deps as api_deps
from app.db import session as db_session
from app.main import app
from app.models.base import Base


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

    old_engine = db_session.engine
    old_session_local = db_session.SessionLocal
    old_app_session_local = app_main.SessionLocal

    db_session.engine = engine
    db_session.SessionLocal = TestingSession
    app_main.SessionLocal = TestingSession
    app.state.testing_session_factory = TestingSession

    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    startup = list(app.router.on_startup)
    shutdown = list(app.router.on_shutdown)
    app.router.on_startup.clear()
    app.router.on_shutdown.clear()
    app.dependency_overrides[api_deps.get_db_dep] = override_get_db

    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()
        app.router.on_startup[:] = startup
        app.router.on_shutdown[:] = shutdown

        db_session.engine = old_engine
        db_session.SessionLocal = old_session_local
        app_main.SessionLocal = old_app_session_local
        app.state.testing_session_factory = None
        engine.dispose()


def auth_headers(user_id: str, role: str) -> dict[str, str]:
    return {"X-User-Id": user_id, "X-Role": role}


@pytest.fixture()
def admin_headers() -> dict[str, str]:
    return auth_headers("admin", "admin")


@pytest.fixture()
def experimenter_headers() -> dict[str, str]:
    return auth_headers("exp-1", "experimenter")


@pytest.fixture()
def approver_headers() -> dict[str, str]:
    return auth_headers("apr-1", "approver")
