# backend/app/routers/settings.py
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.settings import AppSetting

router = APIRouter(prefix="/settings", tags=["settings"])

_DEFAULTS = {"auto_invest": "true", "paper_investment_amount": "1000"}

@router.get("")
async def get_settings(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AppSetting))
    rows = {r.key: r.value for r in result.scalars().all()}
    return {**_DEFAULTS, **rows}

class SettingIn(BaseModel):
    key: str
    value: str

@router.patch("")
async def update_setting(body: SettingIn, db: AsyncSession = Depends(get_db)):
    if body.key not in _DEFAULTS:
        raise HTTPException(status_code=422, detail=f"Unknown setting key: {body.key}")
    result = await db.execute(select(AppSetting).where(AppSetting.key == body.key))
    setting = result.scalar_one_or_none()
    if setting:
        setting.value = body.value
    else:
        db.add(AppSetting(key=body.key, value=body.value))
    await db.commit()
    return {"key": body.key, "value": body.value}
