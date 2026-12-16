"""Tests run on real PostgreSQL, in a separate `<database>_test` database that is
recreated for every run. Application data is never touched."""

from collections.abc import Iterator, Sequence
from contextlib import nullcontext
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from google.genai.models import Models
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.api.analysis import get_client, get_optional_client, get_runner, get_session_factory
from app.core.config import Settings, get_settings
from app.core.database import get_session
from app.main import app
from app.schemas.analysis import Classification
from app.services.analysis import AnalysisRunner
from app.services.gemini import AIResult
from app.services.learning import Example
from tests.test_gemini import VALID

BACKEND_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def no_real_gemini(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests must never call Gemini, even if one forgets to use a stand-in."""

    def refuse(*_, **__):
        raise AssertionError("A test tried to call Gemini. Use a stand-in.")

    monkeypatch.setattr(Models, "generate_content", refuse)


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    settings = get_settings()
    config = Config(BACKEND_DIR / "alembic.ini")
    config.attributes["database_url"] = settings.database_url_for(f"{settings.postgres_db}_test")
    return config


@pytest.fixture(scope="session")
def engine(alembic_config: Config) -> Iterator[Engine]:
    url = alembic_config.attributes["database_url"]
    admin = create_engine(get_settings().database_url_for("postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()

    command.upgrade(alembic_config, "head")
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """A session whose changes, including commits, are rolled back after the test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None, gemini_api_key="test-secret-key"
    )
    yield TestClient(app)
    app.dependency_overrides.clear()


class FakeClassifier:
    """Answers from the message text: "bad" never works, "spoiler" ruins its whole batch."""

    model = "fake"

    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        # The corrections that came with the latest call.
        self.examples: list[Example] = []
        self.error: Exception | None = None
        # Values to answer with instead of the usual ones.
        self.changes: dict[str, str] = {}

    def classify(
        self, messages: list[str], examples: Sequence[Example] = ()
    ) -> list[AIResult | None]:
        self.calls.append(messages)
        self.examples = list(examples)
        if self.error:
            raise self.error
        if len(messages) > 1 and any("spoiler" in message for message in messages):
            return [None] * len(messages)
        return [self._answer(message) for message in messages]

    def _answer(self, message: str) -> AIResult | None:
        if "bad" in message:
            return None
        raw = VALID | ({"priority": "critical"} if "fire" in message else {}) | self.changes
        return AIResult(Classification.model_validate(raw), raw, len(self.examples))


class InlineRunner(AnalysisRunner):
    def _launch(self, work) -> None:
        work()


@pytest.fixture
def classifier(client: TestClient, session: Session) -> FakeClassifier:
    fake, runner = FakeClassifier(), InlineRunner()
    app.dependency_overrides[get_client] = lambda: fake
    app.dependency_overrides[get_optional_client] = lambda: fake
    app.dependency_overrides[get_runner] = lambda: runner
    app.dependency_overrides[get_session_factory] = lambda: lambda: nullcontext(session)
    return fake
