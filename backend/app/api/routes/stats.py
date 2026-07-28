from sqlalchemy import func
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.message import Message
from app.models.device import Device
from app.schemas.stats import DashboardStats
from app.api.deps import get_current_admin

router = APIRouter(prefix="/stats", tags=["stats"], dependencies=[Depends(get_current_admin)])


@router.get("/dashboard", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)):
    total_messages = db.query(func.count(Message.id)).scalar() or 0
    forwarded = db.query(func.count(Message.id)).filter(Message.forwarded_to_telegram == True).scalar() or 0
    devices_active = db.query(func.count(Device.id)).filter(Device.is_active == True).scalar() or 0
    return DashboardStats(
        total_messages=total_messages,
        forwarded_messages=forwarded,
        devices_active=devices_active,
    )