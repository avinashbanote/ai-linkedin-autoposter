from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.services.automation_service import (
    generate_daily_post,
    generate_and_schedule_daily_post,
)

from app.schemas.post import PostResponse


router = APIRouter(
    prefix="/api/v1/automation",
    tags=["Automation"],
)


# ==========================================================
# Generate Daily Post
# ==========================================================

@router.post(
    "/generate/{user_id}",
    response_model=PostResponse,
)
def generate_daily(
    user_id: int,
    db: Session = Depends(get_db),
):
    return generate_daily_post(
        db=db,
        user_id=user_id,
    )


# ==========================================================
# Generate + Schedule Daily Post
# ==========================================================

@router.post(
    "/schedule/{user_id}",
    response_model=PostResponse,
)
def generate_and_schedule(
    user_id: int,
    scheduled_time: datetime,
    db: Session = Depends(get_db),
):
    return generate_and_schedule_daily_post(
        db=db,
        user_id=user_id,
        scheduled_time=scheduled_time,
    )