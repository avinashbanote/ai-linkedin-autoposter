import time
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from app.db.database import SessionLocal
from app.models.post import Post
from app.models.user import User
from app.services.linkedin_service import LinkedInService


# ==========================================================
# CONFIGURATION
# ==========================================================

INDIA_TIMEZONE = ZoneInfo("Asia/Kolkata")

CHECK_INTERVAL_SECONDS = 10


# ==========================================================
# TIME HELPERS
# ==========================================================

def get_india_time():
    """
    Return current India time as timezone-aware datetime.
    """
    return datetime.now(INDIA_TIMEZONE)


def get_india_time_naive():
    """
    Return current India time without timezone information.

    Database scheduled_time is currently stored as a naive
    datetime, so comparisons are made using naive IST.
    """
    return get_india_time().replace(tzinfo=None)


def normalize_scheduled_time(scheduled_time):
    """
    Normalize scheduled_time into naive India time.

    Supports both:
        - timezone-aware datetime
        - naive datetime
    """

    if scheduled_time is None:
        return None

    if scheduled_time.tzinfo is not None:
        return (
            scheduled_time
            .astimezone(INDIA_TIMEZONE)
            .replace(tzinfo=None)
        )

    return scheduled_time


# ==========================================================
# GET LINKEDIN USER
# ==========================================================

def get_linkedin_user(db, post):
    """
    Get the user belonging to the scheduled post.
    """

    user = (
        db.query(User)
        .filter(User.id == post.user_id)
        .first()
    )

    return user


# ==========================================================
# PUBLISH ONE POST
# ==========================================================

def publish_post(db, post):
    """
    Publish one scheduled post to LinkedIn.
    """

    print("\n" + "=" * 70)
    print("PROCESSING SCHEDULED POST")
    print("=" * 70)

    print("POST ID          :", post.id)
    print("STATUS           :", post.status)
    print("SCHEDULED TIME   :", post.scheduled_time)
    print("USER ID          :", post.user_id)

    # ------------------------------------------------------
    # Get user
    # ------------------------------------------------------

    user = get_linkedin_user(
        db=db,
        post=post,
    )

    if not user:

        print(
            "ERROR: User not found."
        )

        return False

    print("USER NAME        :", user.name)
    print("USER EMAIL       :", user.email)

    # ------------------------------------------------------
    # LinkedIn access token
    # ------------------------------------------------------

    if not user.linkedin_access_token:

        print(
            "ERROR: LinkedIn access token is missing."
        )

        print(
            "The user must connect LinkedIn before "
            "the scheduled post can be published."
        )

        print(
            "Post will remain Scheduled and "
            "will be retried."
        )

        return False

    # ------------------------------------------------------
    # LinkedIn ID
    # ------------------------------------------------------

    if not user.linkedin_id:

        print(
            "ERROR: LinkedIn ID is missing."
        )

        print(
            "Post will remain Scheduled and "
            "will be retried."
        )

        return False

    # ------------------------------------------------------
    # Post content
    # ------------------------------------------------------

    text = (
        post.edited_text
        or post.generated_text
        or ""
    ).strip()

    if not text:

        print(
            f"ERROR: Post {post.id} has no content."
        )

        return False

    print(
        "CONTENT LENGTH   :",
        len(text),
    )

    # ------------------------------------------------------
    # LinkedIn author URN
    # ------------------------------------------------------

    author_urn = (
        f"urn:li:person:{user.linkedin_id}"
    )

    print(
        "LINKEDIN AUTHOR  :",
        author_urn,
    )

    # ------------------------------------------------------
    # Mark as publishing
    # ------------------------------------------------------

    post.status = "Publishing"

    db.commit()
    db.refresh(post)

    # ------------------------------------------------------
    # Publish
    # ------------------------------------------------------

    try:

        print(
            "Publishing scheduled post to LinkedIn..."
        )

        linkedin_response = (
            LinkedInService.create_post(
                access_token=user.linkedin_access_token,
                author_urn=author_urn,
                text=text,
            )
        )

        print(
            "LINKEDIN RESPONSE :",
            linkedin_response,
        )

        # --------------------------------------------------
        # Validate response
        # --------------------------------------------------

        if not linkedin_response:

            raise RuntimeError(
                "LinkedIn returned an empty response."
            )

        linkedin_post_id = (
            linkedin_response.get("linkedin_post_id")
            or linkedin_response.get("id")
            or linkedin_response.get("post_id")
        )

        if not linkedin_post_id:

            raise RuntimeError(
                "LinkedIn response did not contain a post ID."
            )

        # --------------------------------------------------
        # Update database
        # --------------------------------------------------

        post.status = "Published"

        post.published_time = datetime.utcnow()

        post.linkedin_post_id = str(
            linkedin_post_id
        )

        db.commit()
        db.refresh(post)

        # --------------------------------------------------
        # Success
        # --------------------------------------------------

        print("\n" + "=" * 70)
        print("POST PUBLISHED SUCCESSFULLY")
        print("=" * 70)

        print(
            "POST ID          :",
            post.id,
        )

        print(
            "LINKEDIN POST ID :",
            linkedin_post_id,
        )

        print(
            "PUBLISHED AT     :",
            get_india_time(),
        )

        print("=" * 70)

        return True

    except Exception as e:

        db.rollback()

        # Re-load post after rollback
        post = (
            db.query(Post)
            .filter(Post.id == post.id)
            .first()
        )

        if post:

            post.status = "Scheduled"

            db.commit()

        print("\n" + "=" * 70)
        print("SCHEDULED POST FAILED")
        print("=" * 70)

        print(
            "POST ID :",
            post.id if post else "Unknown",
        )

        print(
            "ERROR   :",
            str(e),
        )

        print(
            "Post remains Scheduled "
            "and will be retried."
        )

        print("=" * 70)

        return False


# ==========================================================
# PROCESS SCHEDULED POSTS
# ==========================================================

def process_scheduled_posts():
    """
    Find scheduled posts whose scheduled time has arrived
    and publish them automatically.
    """

    db = SessionLocal()

    try:

        # --------------------------------------------------
        # Current India time
        # --------------------------------------------------

        now = get_india_time_naive()

        print(
            f"[Scheduler] Current India Time: {now}"
        )

        # --------------------------------------------------
        # Get scheduled posts
        # --------------------------------------------------

        scheduled_posts = (
            db.query(Post)
            .filter(
                Post.status == "Scheduled"
            )
            .order_by(
                Post.scheduled_time.asc()
            )
            .all()
        )

        if not scheduled_posts:

            print(
                "[Scheduler] No scheduled posts found."
            )

            return

        # --------------------------------------------------
        # Find due posts
        # --------------------------------------------------

        due_posts = []

        for post in scheduled_posts:

            if not post.scheduled_time:

                print(
                    f"[Scheduler] Post {post.id} "
                    "has no scheduled time."
                )

                continue

            scheduled_time = (
                normalize_scheduled_time(
                    post.scheduled_time
                )
            )

            print(
                f"[Scheduler] Post {post.id} "
                f"| Scheduled: {scheduled_time} "
                f"| Now: {now}"
            )

            if scheduled_time <= now:

                due_posts.append(post)

        # --------------------------------------------------
        # Nothing due
        # --------------------------------------------------

        if not due_posts:

            print(
                "[Scheduler] No posts are due yet."
            )

            return

        # --------------------------------------------------
        # Process due posts
        # --------------------------------------------------

        print("\n" + "=" * 70)

        print(
            f"SCHEDULER FOUND "
            f"{len(due_posts)} DUE POST(S)"
        )

        print("=" * 70)

        for post in due_posts:

            try:

                publish_post(
                    db=db,
                    post=post,
                )

            except Exception as e:

                db.rollback()

                print("\n" + "=" * 70)
                print(
                    "UNEXPECTED SCHEDULED POST ERROR"
                )
                print("=" * 70)

                print(
                    "POST ID :",
                    post.id,
                )

                print(
                    "ERROR   :",
                    str(e),
                )

                print(
                    "Post remains Scheduled "
                    "and will be retried."
                )

                print("=" * 70)

    except Exception as e:

        db.rollback()

        print("\n" + "=" * 70)
        print("SCHEDULER PROCESS ERROR")
        print("=" * 70)

        print(
            "ERROR :",
            str(e),
        )

        print("=" * 70)

    finally:

        db.close()


# ==========================================================
# SCHEDULER LOOP
# ==========================================================

def scheduler_loop():
    """
    Background scheduler loop.

    Checks the database every 10 seconds.
    """

    print("\n" + "=" * 70)
    print("LINKEDIN SCHEDULER WORKER STARTED")
    print("=" * 70)

    print(
        "TIMEZONE         : Asia/Kolkata"
    )

    print(
        "CHECK INTERVAL   :",
        f"{CHECK_INTERVAL_SECONDS} seconds",
    )

    print(
        "CURRENT IST TIME :",
        get_india_time(),
    )

    print("=" * 70)

    while True:

        try:

            process_scheduled_posts()

        except Exception as e:

            print("\n" + "=" * 70)
            print("SCHEDULER WORKER ERROR")
            print("=" * 70)

            print(
                "ERROR :",
                str(e),
            )

            print("=" * 70)

        time.sleep(
            CHECK_INTERVAL_SECONDS
        )


# ==========================================================
# WORKER CONTROL
# ==========================================================

_worker_thread = None

_worker_lock = threading.Lock()


def start_scheduler_worker():
    """
    Start scheduler worker only once.
    """

    global _worker_thread

    with _worker_lock:

        # --------------------------------------------------
        # Already running
        # --------------------------------------------------

        if (
            _worker_thread is not None
            and _worker_thread.is_alive()
        ):

            print(
                "[Scheduler] Worker is already running."
            )

            return _worker_thread

        # --------------------------------------------------
        # Create worker
        # --------------------------------------------------

        _worker_thread = threading.Thread(
            target=scheduler_loop,
            daemon=True,
            name="LinkedInSchedulerWorker",
        )

        _worker_thread.start()

        print(
            "[Scheduler] Background worker "
            "thread started."
        )

        return _worker_thread


# ==========================================================
# CHECK WORKER STATUS
# ==========================================================

def is_scheduler_running():
    """
    Return True if scheduler worker is alive.
    """

    return (
        _worker_thread is not None
        and _worker_thread.is_alive()
    )