import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.seed import DEMO_USER_EMAIL, seed_demo_user


def test_migrations_match_models(engine: Engine, alembic_config: Config):
    command.check(alembic_config)


def test_seed_is_repeatable(session: Session):
    seed_demo_user(session)
    seed_demo_user(session)
    count = session.scalar(select(func.count()).where(User.email == DEMO_USER_EMAIL))
    assert count == 1


def test_database_rejects_unknown_status(session: Session):
    with pytest.raises(IntegrityError, match="ck_imports_status"):
        session.execute(
            text(
                "WITH u AS (INSERT INTO users (email) VALUES ('a@example.com') RETURNING id) "
                "INSERT INTO imports (user_id, filename, status) SELECT id, 'a.csv', 'nope' FROM u"
            )
        )
