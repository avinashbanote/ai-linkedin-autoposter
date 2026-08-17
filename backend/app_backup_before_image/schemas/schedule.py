from datetime import datetime

from pydantic import BaseModel


class ScheduleRequest(BaseModel):
    post_id: int
    scheduled_time: datetime


class ScheduleResponse(BaseModel):
    id: int
    status: str
    scheduled_time: datetime

    class Config:
        from_attributes = True