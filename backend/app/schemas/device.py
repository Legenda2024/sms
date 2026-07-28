from pydantic import BaseModel


class DeviceBase(BaseModel):
    name: str
    host: str
    port: int = 80
    username: str = ""
    password: str = ""
    line_label: str = ""
    is_active: bool = True
    poll_interval_seconds: int = 20


class DeviceCreate(DeviceBase):
    pass


class DeviceUpdate(DeviceBase):
    pass


class DeviceOut(DeviceBase):
    id: int

    class Config:
        from_attributes = True
