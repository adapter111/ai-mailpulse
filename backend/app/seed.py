"""Create the built-in demo user. Safe to run repeatedly."""

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.database import get_engine
from app.models import User

DEMO_USER_EMAIL = "demo@example.com"


def seed_demo_user(session: Session) -> None:
    session.execute(insert(User).values(email=DEMO_USER_EMAIL).on_conflict_do_nothing())
    session.commit()


if __name__ == "__main__":
    with Session(get_engine()) as session:
        seed_demo_user(session)
