# backend/app/scheduler.py
from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

scheduler = AsyncIOScheduler(timezone="America/New_York")

_last_morning: dict = {"status": "never", "ran_at": None}
_last_evening: dict = {"status": "never", "ran_at": None}

async def _morning_wrapper():
    from datetime import datetime
    _last_morning["ran_at"] = datetime.now().isoformat()
    try:
        from app.database import AsyncSessionLocal
        from app.services.morning_job import run_morning_job
        async with AsyncSessionLocal() as db:
            await run_morning_job(db)
        _last_morning["status"] = "success"
    except Exception as e:
        _last_morning["status"] = f"error: {e}"

async def _evening_wrapper():
    from datetime import datetime
    _last_evening["ran_at"] = datetime.now().isoformat()
    try:
        from app.database import AsyncSessionLocal
        from app.services.evening_job import run_evening_job
        async with AsyncSessionLocal() as db:
            await run_evening_job(db)
        _last_evening["status"] = "success"
    except Exception as e:
        _last_evening["status"] = f"error: {e}"

def start_scheduler():
    scheduler.add_job(_morning_wrapper, CronTrigger(hour=6, minute=0))
    scheduler.add_job(_evening_wrapper, CronTrigger(hour=19, minute=0))
    scheduler.start()

def get_scheduler_status() -> dict:
    jobs = scheduler.get_jobs()
    morning_job = next(iter(jobs), None)
    evening_job = next(iter(jobs[1:]), None) if len(jobs) > 1 else None
    return {
        "morning": {
            "last": _last_morning,
            "next_run": morning_job.next_run_time.isoformat() if morning_job and morning_job.next_run_time else None,
        },
        "evening": {
            "last": _last_evening,
            "next_run": evening_job.next_run_time.isoformat() if evening_job and evening_job.next_run_time else None,
        },
    }
