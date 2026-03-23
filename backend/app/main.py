# backend/app/main.py
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401 — ensures all models are registered on Base
from .config import settings
from .database import init_db
from .routers.charts import router as charts_router
from .routers.portfolio import router as portfolio_router
from .routers.recommendations import router as recommendations_router
from .routers.scheduler import router as scheduler_router
from .routers.settings import router as settings_router
from .routers.signals import router as signals_router
from .scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    start_scheduler()
    yield

app = FastAPI(title="AI Stock App", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(recommendations_router, prefix="/api")
app.include_router(portfolio_router, prefix="/api")
app.include_router(signals_router, prefix="/api")
app.include_router(charts_router, prefix="/api")
app.include_router(scheduler_router, prefix="/api")
app.include_router(settings_router, prefix="/api")

@app.get("/health")
async def health():
    return {"status": "ok"}
