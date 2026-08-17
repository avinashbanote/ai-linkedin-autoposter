from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.post import Post


# ==========================================================
# Schedule Post
# ==========================================================

def schedule_post(
    db: Session,
    post_id: int,
    scheduled_time: datetime,
):
    # ------------------------------------------------------
    # Find Post
    # ------------------------------------------------------

    post = (
        db.query(Post)
        .filter(Post.id == post_id)
        .first()
    )

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found",
        )

    # ------------------------------------------------------
    # Check timezone
    # ------------------------------------------------------

    if scheduled_time.tzinfo is None:
        scheduled_time = scheduled_time.replace(
            tzinfo=timezone.utc
        )

    # ------------------------------------------------------
    # Convert requested time to UTC
    # ------------------------------------------------------

    scheduled_time_utc = scheduled_time.astimezone(
        timezone.utc
    )

    # ------------------------------------------------------
    # Current UTC time
    # ------------------------------------------------------

    now = datetime.now(timezone.utc)

    # ------------------------------------------------------
    # Check future time
    # ------------------------------------------------------

    if scheduled_time_utc <= now:
        raise HTTPException(
            status_code=400,
            detail="Scheduled time must be in the future",
        )

    # ------------------------------------------------------
    # Save schedule
    # ------------------------------------------------------

    post.scheduled_time = scheduled_time_utc
    post.status = "Scheduled"

    db.commit()
    db.refresh(post)

    return {
        "id": post.id,
        "status": post.status,
        "scheduled_time": post.scheduled_time,
    }


# ==========================================================
# Get Scheduled Posts
# ==========================================================

def get_scheduled_posts(
    db: Session,
):
    posts = (
        db.query(Post)
        .filter(
            Post.status == "Scheduled",
            Post.scheduled_time.isnot(None),
        )
        .order_by(
            Post.scheduled_time.asc()
        )
        .all()
    )

    return posts


# ==========================================================
# Cancel Scheduled Post
# ==========================================================

def cancel_schedule(
    db: Session,
    post_id: int,
):
    # ------------------------------------------------------
    # Find Post
    # ------------------------------------------------------

    post = (
        db.query(Post)
        .filter(Post.id == post_id)
        .first()
    )

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found",
        )

    # ------------------------------------------------------
    # Check whether post is scheduled
    # ------------------------------------------------------

    if post.status != "Scheduled":
        raise HTTPException(
            status_code=400,
            detail="Post is not scheduled",
        )

    # ------------------------------------------------------
    # Cancel schedule
    # ------------------------------------------------------

    post.status = "Draft"
    post.scheduled_time = None

    db.commit()
    db.refresh(post)

    return {
        "success": True,
        "message": "Post schedule cancelled successfully.",
        "post_id": post.id,
        "status": post.status,
    }