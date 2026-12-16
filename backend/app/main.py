import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.services.bin import purge_regularly
from app.services.mailbox import check_regularly


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    tasks = [asyncio.create_task(purge_regularly()), asyncio.create_task(check_regularly())]
    yield
    for task in tasks:
        task.cancel()


app = FastAPI(title="Ops Assistant API", version="0.1.0", lifespan=lifespan)
app.include_router(router)
