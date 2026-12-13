import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.services.bin import purge_regularly


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    task = asyncio.create_task(purge_regularly())
    yield
    task.cancel()


app = FastAPI(title="AI Business Operations Assistant API", version="0.1.0", lifespan=lifespan)
app.include_router(router)
