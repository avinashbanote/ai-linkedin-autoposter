from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.post import Post
from app.models.user import User

from app.services.post_service import create_post


# ==========================================================
# India Timezone
# ==========================================================

IST = ZoneInfo("Asia/Kolkata")


# ==========================================================
# Convert scheduled time to UTC
# ==========================================================

def convert_to_utc(scheduled_time: datetime) -> datetime:
    """
    Convert incoming scheduled time to UTC.

    If timezone is provided:
        Use that timezone.

    If timezone is NOT provided:
        Treat the time as India Standard Time (IST).

    Database stores UTC as naive datetime.
    """

    # ------------------------------------------------------
    # If no timezone was provided, assume IST
    # ------------------------------------------------------

    if scheduled_time.tzinfo is None:
        scheduled_time = scheduled_time.replace(
            tzinfo=IST
        )

    # ------------------------------------------------------
    # Convert to UTC
    # ------------------------------------------------------

    utc_time = scheduled_time.astimezone(
        timezone.utc
    )

    # ------------------------------------------------------
    # Remove timezone because SQLite stores naive datetime
    # ------------------------------------------------------

    return utc_time.replace(tzinfo=None)


# ==========================================================
# Generate Daily Post
# ==========================================================

def generate_daily_post(
    db: Session,
    user_id: int,
):
    """
    Automatically select the latest article,
    generate an AI LinkedIn post,
    and save it as a Draft.
    """

    # ------------------------------------------------------
    # Find User
    # ------------------------------------------------------

    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    # ------------------------------------------------------
    # Check LinkedIn connection
    # ------------------------------------------------------

    if not user.linkedin_access_token:
        raise HTTPException(
            status_code=400,
            detail="LinkedIn account not connected",
        )

    # ------------------------------------------------------
    # Get Latest Article
    # ------------------------------------------------------

    article = (
        db.query(Article)
        .order_by(Article.id.desc())
        .first()
    )

    if not article:
        raise HTTPException(
            status_code=404,
            detail="No articles available",
        )

    # ------------------------------------------------------
    # Check Existing Post
    # ------------------------------------------------------

    existing_post = (
        db.query(Post)
        .filter(
            Post.user_id == user_id,
            Post.article_id == article.id,
        )
        .first()
    )

    if existing_post:
        return existing_post

    # ------------------------------------------------------
    # Generate AI Post
    # ------------------------------------------------------

    post = create_post(
        db=db,
        user_id=user_id,
        article_id=article.id,
    )

    return post


# ==========================================================
# Generate + Schedule Daily Post
# ==========================================================

def generate_and_schedule_daily_post(
    db: Session,
    user_id: int,
    scheduled_time: datetime,
):
    """
    Generate a daily LinkedIn post and schedule it.
    """

    # ------------------------------------------------------
    # Convert requested time to UTC
    # ------------------------------------------------------

    scheduled_time_utc = convert_to_utc(
        scheduled_time
    )

    # ------------------------------------------------------
    # Current UTC time
    # ------------------------------------------------------

    now_utc = datetime.utcnow()

    # ------------------------------------------------------
    # Validate future time
    # ------------------------------------------------------

    if scheduled_time_utc <= now_utc:
        raise HTTPException(
            status_code=400,
            detail="Scheduled time must be in the future",
        )

    # ------------------------------------------------------
    # Find User
    # ------------------------------------------------------

    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    # ------------------------------------------------------
    # Generate Post
    # ------------------------------------------------------

    post = generate_daily_post(
        db=db,
        user_id=user_id,
    )

    # ------------------------------------------------------
    # Published Post Cannot Be Scheduled
    # ------------------------------------------------------

    if post.status == "Published":
        raise HTTPException(
            status_code=400,
            detail="Post has already been published",
        )

    # ------------------------------------------------------
    # Schedule / Reschedule
    # ------------------------------------------------------

    post.status = "Scheduled"

    post.scheduled_time = scheduled_time_utc

    db.commit()
    db.refresh(post)

    return post