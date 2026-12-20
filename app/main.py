from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import Settings, get_settings
from app.core.db import create_pool
from app.core.logging import setup_logging
from app.routers import health


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        setup_logging(resolved.log_level)
        pool = create_pool(resolved)
        pool.open(wait=False)
        app.state.pool = pool
        try:
            yield
        finally:
            pool.close()

    app = FastAPI(title="mortgage-ai-assistant", lifespan=lifespan)
    app.state.settings = resolved
    app.include_router(health.router)
    return app


app = create_app()
