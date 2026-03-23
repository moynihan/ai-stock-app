# backend/app/routers/scheduler.py
from __future__ import annotations

from fastapi import APIRouter

from app.scheduler import get_scheduler_status

router = APIRouter(prefix="/scheduler", tags=["scheduler"])

@router.get("/status")
async def status():
    return get_scheduler_status()
