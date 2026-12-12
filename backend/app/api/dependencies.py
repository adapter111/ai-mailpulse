from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_session
from app.models import User
from app.seed import DEMO_USER_EMAIL, seed_demo_user

SessionDep = Annotated[Session, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_current_user(session: SessionDep) -> User:
    """The MVP has no login, so everything belongs to the demo user."""
    query = select(User).where(User.email == DEMO_USER_EMAIL)
    user = session.scalar(query)
    if user is None:
        seed_demo_user(session)
        user = session.scalars(query).one()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
