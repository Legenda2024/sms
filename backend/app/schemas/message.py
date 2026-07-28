from datetime import datetime
from pydantic import BaseModel


class MessageOut(BaseModel):
    id: int
    device_id: int
    sender: str
    raw_text: str
    redacted_text: str
    received_at: datetime
    forwarded_to_telegram: bool

    class Config:
        from_attributes = True
