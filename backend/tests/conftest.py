"""Fixtures: every test gets a fresh temp SQLite DB and a fresh FastAPI app."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.database import Base
from app.main import create_app
from tests.helpers import make_settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return make_settings(tmp_path)


@pytest.fixture
def app(settings: Settings) -> Iterator[FastAPI]:
    application = create_app(settings)
    Base.metadata.create_all(application.state.engine)
    try:
        yield application
    finally:
        Base.metadata.drop_all(application.state.engine)
        application.state.engine.dispose()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def session_factory(app: FastAPI) -> sessionmaker[Session]:
    return app.state.session_factory


@pytest.fixture
def app_factory(tmp_path: Path) -> Iterator[Callable[..., FastAPI]]:
    """Build isolated extra apps (e.g. TRUST_PROXY=true) sharing no state."""
    applications: list[FastAPI] = []

    def _create(**overrides: Any) -> FastAPI:
        base_dir = tmp_path / f"app_{len(applications)}"
        base_dir.mkdir()
        application = create_app(make_settings(base_dir, **overrides))
        Base.metadata.create_all(application.state.engine)
        applications.append(application)
        return application

    yield _create
    for application in applications:
        application.state.engine.dispose()
