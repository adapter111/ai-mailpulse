from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings
from app.models import Base


def run_migrations() -> None:
    # Tests pass their own URL; everything else uses the application settings.
    url = context.config.attributes.get("database_url") or get_settings().database_url
    with create_engine(url).connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline migrations are not supported.")

run_migrations()
