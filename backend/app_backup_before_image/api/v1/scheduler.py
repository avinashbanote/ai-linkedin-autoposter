from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.schemas.schedule import (
    ScheduleRequest,
    ScheduleResponse,
)

from app.services.scheduler_service import (
    schedule_post,
    get_scheduled_posts,
    cancel_schedule,
)

from app.schemas.post import PostResponse

router = APIRouter(
    prefix="/api/v1/scheduler",
    tags=["Scheduler"],
)


# ------------------------------------
# Schedule a Draft Post
# ------------------------------------
@router.post(
    "/schedule",
    response_model=ScheduleResponse,
)
def schedule(
    request: ScheduleRequest,
    db: Session = Depends(get_db),
):
    return schedule_post(
        db=db,
        post_id=request.post_id,
        scheduled_time=request.scheduled_time,
    )


# ------------------------------------
# List All Scheduled Posts
# ------------------------------------
@router.get(
    "/",
    response_model=list[PostResponse],
)
def scheduled_posts(
    db: Session = Depends(get_db),
):
    return get_scheduled_posts(db)


# ------------------------------------
# Cancel Schedule
# ------------------------------------
@router.delete("/{post_id}")
def cancel(
    post_id: int,
    db: Session = Depends(get_db),
):
    return cancel_schedule(
        db=db,
        post_id=post_id,
    )