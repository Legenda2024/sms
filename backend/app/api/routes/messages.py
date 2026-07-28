from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.message import Message
from app.schemas.message import MessageOut
from app.api.deps import get_current_admin

router = APIRouter(prefix="/messages", tags=["messages"], dependencies=[Depends(get_current_admin)])


@router.get("", response_model=list[MessageOut])
def list_messages(
    db: Session = Depends(get_db),
    device_id: int | None = None,
    sender: str | None = None,
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    limit: int = 50,
    offset: int = 0,
):
    q = db.query(Message)
    if device_id:
        q = q.filter(Message.device_id == device_id)
    if sender:
        q = q.filter(Message.sender.ilike(f"%{sender}%"))
    if date_from:
        q = q.filter(Message.received_at >= date_from)
    if date_to:
        q = q.filter(Message.received_at <= date_to)
    return q.order_by(Message.received_at.desc()).offset(offset).limit(min(limit, 200)).all()
