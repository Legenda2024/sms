import asyncio
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal
from app.models.device import Device
from app.models.message import Message
from app.services.goip_client import GoIPClient
from app.services.redactor import redact_sensitive
from app.services.telegram import send_telegram
from app.core.config import settings


async def run_poller():
    client = GoIPClient()
    while True:
        db: Session = SessionLocal()
        try:
            devices = db.query(Device).filter(Device.is_active == True).all()
            for d in devices:
                try:
                    messages = await client.fetch_sms(d.host, d.port, d.username, d.password)
                    for m in messages:
                        external_id = str(m.get("id") or f"{d.id}-{m.get('from','')}-{m.get('received_at','')}")
                        raw_text = str(m.get("text", ""))
                        redacted = redact_sensitive(raw_text) if settings.redact_sensitive_digits else raw_text
                        msg = Message(
                            external_id=external_id,
                            device_id=d.id,
                            sender=str(m.get("from", "")),
                            raw_text=raw_text,
                            redacted_text=redacted,
                            received_at=datetime.now(timezone.utc),
                            forwarded_to_telegram=False,
                        )
                        db.add(msg)
                        try:
                            db.commit()
                            preview = f"[{d.name}] {redacted[:500]}"
                            forwarded = await send_telegram(preview)
                            if forwarded:
                                msg.forwarded_to_telegram = True
                                db.commit()
                        except IntegrityError:
                            db.rollback()
                except Exception:
                    db.rollback()
        finally:
            db.close()
        await asyncio.sleep(settings.poller_interval_seconds)
