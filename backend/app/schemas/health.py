from typing import Literal

from pydantic import BaseModel


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    database: bool
    # Whether a key is set. The key itself is never returned.
    gemini_configured: bool
