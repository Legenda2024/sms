from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_messages: int
    forwarded_messages: int
    devices_active: int
