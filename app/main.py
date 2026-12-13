from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.glados import GladosApi
from app.handlers import api_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.glados = GladosApi(settings.GLADOS_BASE_URL)
    yield
    app.state.glados.close()


app = FastAPI(lifespan=lifespan)

app.include_router(api_router)
