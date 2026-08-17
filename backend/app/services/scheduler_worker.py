import threading
import time
from datetime import datetime

from zoneinfo import ZoneInfo

from app.db.database import SessionLocal
from app.models.post import Post
from app.services.linkedin_service import publish_post


# ==========================================================
# CONFIGURATION
# ==========================================================

INDIA_TZ = ZoneInfo("Asia/Kolkata")

CHECK_INTERVAL = 10

_worker_thread = None
_worker_running = False


# ==========================================================
# CURRENT INDIA TIME
# ==========================================================

def get_india_time():
    """
    Return the current time in Asia/Kolkata timezone.
    """

    return datetime.now(INDIA_TZ)


# ==========================================================
# NORMALIZE DATABASE DATETIME
# ==========================================================

def normalize_datetime(value):
    """
    Convert a database datetime into a timezone-aware
    Asia/Kolkata datetime.

    SQLite often returns naive datetime objects.
    """

    if value is None:
        return None

    if value.tzinfo is None:

        return value.replace(
            tzinfo=INDIA_TZ
        )

    return value.astimezone(
        INDIA_TZ
    )


# ==========================================================
# FIND DUE POSTS
# ==========================================================

def get_due_posts(db, now):
    """
    Find scheduled posts whose scheduled time
    has arrived.
    """

    posts = (
        db.query(Post)
        .filter(
            Post.status.in_([
                "scheduled",
                "Scheduled",
            ]),
            Post.scheduled_time.isnot(None),
        )
        .all()
    )

    due_posts = []

    for post in posts:

        scheduled_time = normalize_datetime(
            post.scheduled_time
        )

        if scheduled_time is None:
            continue

        if scheduled_time <= now:

            due_posts.append(
                post
            )

    return due_posts


# ==========================================================
# PROCESS ONE POST
# ==========================================================

def process_scheduled_post(
    db,
    post,
):
    """
    Publish one scheduled LinkedIn post.

    Flow:

        Scheduled Post
              ↓
        LinkedIn Publisher
              ↓
        Published
    """

    print()
    print("=" * 70)
    print("PROCESSING SCHEDULED POST")
    print("=" * 70)

    print(
        "POST ID          :",
        post.id,
    )

    print(
        "STATUS           :",
        post.status,
    )

    print(
        "SCHEDULED TIME   :",
        post.scheduled_time,
    )

    print(
        "USER ID          :",
        post.user_id,
    )

    print(
        "IMAGE URL        :",
        post.image_url,
    )

    # ------------------------------------------------------
    # Select final text
    # ------------------------------------------------------

    final_text = (
        post.edited_text
        or post.generated_text
        or ""
    ).strip()

    if not final_text:

        print(
            "[Scheduler] ERROR: Post has no text."
        )

        post.status = "failed"

        db.commit()

        return False

    # ------------------------------------------------------
    # Mark as publishing
    # ------------------------------------------------------

    post.status = "publishing"

    db.commit()

    # ------------------------------------------------------
    # Publish to LinkedIn
    # ------------------------------------------------------

    try:

        print()
        print("=" * 70)
        print("PUBLISHING SCHEDULED POST")
        print("=" * 70)

        print(
            "POST ID:",
            post.id,
        )

        print(
            "IMAGE:",
            bool(post.image_url),
        )

        print(
            "TEXT LENGTH:",
            len(final_text),
        )

        # --------------------------------------------------
        # IMPORTANT
        #
        # Your existing linkedin_service.publish_post()
        # handles the LinkedIn image + text publishing flow.
        # --------------------------------------------------

        result = publish_post(
            post=post,
            text=final_text,
        )

        print()
        print("=" * 70)
        print("LINKEDIN PUBLISH RESULT")
        print("=" * 70)

        print(
            "RESULT:",
            result,
        )

        # --------------------------------------------------
        # Extract LinkedIn post ID
        # --------------------------------------------------

        linkedin_post_id = None

        if isinstance(result, dict):

            linkedin_post_id = (
                result.get("linkedin_post_id")
                or result.get("id")
                or result.get("post_id")
            )

        elif isinstance(result, str):

            linkedin_post_id = result

        # --------------------------------------------------
        # Save published information
        # --------------------------------------------------

        post.status = "published"

        if linkedin_post_id:

            post.linkedin_post_id = (
                linkedin_post_id
            )

        post.published_time = (
            get_india_time()
        )

        db.commit()

        db.refresh(post)

        print()
        print("=" * 70)
        print("POST PUBLISHED SUCCESSFULLY")
        print("=" * 70)

        print(
            "POST ID          :",
            post.id,
        )

        print(
            "LINKEDIN POST ID :",
            post.linkedin_post_id,
        )

        print(
            "IMAGE URL        :",
            post.image_url,
        )

        print(
            "PUBLISHED TIME   :",
            post.published_time,
        )

        print("=" * 70)

        return True

    except Exception as exc:

        print()
        print("=" * 70)
        print("LINKEDIN PUBLISH FAILED")
        print("=" * 70)

        print(
            "POST ID:",
            post.id,
        )

        print(
            "ERROR:",
            exc,
        )

        print("=" * 70)

        # --------------------------------------------------
        # Mark failed
        # --------------------------------------------------

        post.status = "failed"

        db.commit()

        return False


# ==========================================================
# SCHEDULER LOOP
# ==========================================================

def scheduler_loop():
    """
    Background scheduler loop.

    Checks the database every CHECK_INTERVAL seconds.
    """

    global _worker_running

    print()
    print("=" * 70)
    print("LINKEDIN SCHEDULER WORKER STARTED")
    print("=" * 70)

    print(
        "TIMEZONE         : Asia/Kolkata"
    )

    print(
        "CHECK INTERVAL   :",
        CHECK_INTERVAL,
        "seconds",
    )

    print(
        "CURRENT IST TIME :",
        get_india_time(),
    )

    print("=" * 70)

    _worker_running = True

    while _worker_running:

        db = None

        try:

            # --------------------------------------------------
            # Open database session
            # --------------------------------------------------

            db = SessionLocal()

            now = get_india_time()

            print(
                f"[Scheduler] Current India Time: "
                f"{now.replace(tzinfo=None)}"
            )

            # --------------------------------------------------
            # Find due posts
            # --------------------------------------------------

            due_posts = get_due_posts(
                db,
                now,
            )

            if not due_posts:

                print(
                    "[Scheduler] No scheduled posts found."
                )

            else:

                print()
                print("=" * 70)
                print(
                    f"SCHEDULER FOUND "
                    f"{len(due_posts)} DUE POST(S)"
                )
                print("=" * 70)

                # --------------------------------------------------
                # Process each due post
                # --------------------------------------------------

                for post in due_posts:

                    try:

                        process_scheduled_post(
                            db,
                            post,
                        )

                    except Exception as exc:

                        print(
                            "[Scheduler] "
                            f"Unexpected post error: {exc}"
                        )

                        try:

                            post.status = "failed"

                            db.commit()

                        except Exception:
                            db.rollback()

            # --------------------------------------------------
            # Close DB
            # --------------------------------------------------

            db.close()

            db = None

        except Exception as exc:

            print()
            print("=" * 70)
            print("SCHEDULER LOOP ERROR")
            print("=" * 70)

            print(
                "ERROR:",
                exc,
            )

            print("=" * 70)

            if db:

                try:
                    db.rollback()
                    db.close()
                except Exception:
                    pass

        # ------------------------------------------------------
        # Wait
        # ------------------------------------------------------

        time.sleep(
            CHECK_INTERVAL
        )

    print(
        "[Scheduler] Background worker stopped."
    )


# ==========================================================
# START SCHEDULER WORKER
# ==========================================================

def start_scheduler():
    """
    Start the scheduler worker in a background thread.

    Safe to call multiple times.
    """

    global _worker_thread
    global _worker_running

    # ------------------------------------------------------
    # Already running
    # ------------------------------------------------------

    if (
        _worker_thread is not None
        and _worker_thread.is_alive()
    ):

        print(
            "[Scheduler] Worker already running."
        )

        return _worker_thread

    # ------------------------------------------------------
    # Start worker
    # ------------------------------------------------------

    _worker_running = True

    _worker_thread = threading.Thread(
        target=scheduler_loop,
        name="linkedin-scheduler-worker",
        daemon=True,
    )

    _worker_thread.start()

    print(
        "[Scheduler] Background worker thread started."
    )

    return _worker_thread


# ==========================================================
# STOP SCHEDULER WORKER
# ==========================================================

def stop_scheduler():
    """
    Stop the background scheduler worker.
    """

    global _worker_running

    _worker_running = False

    print(
        "[Scheduler] Stop signal sent."
    )


# ==========================================================
# COMPATIBILITY FUNCTION
# ==========================================================

def scheduler_worker():
    """
    Compatibility entry point.

    Some versions of main.py may import:

        from app.services.scheduler_worker import scheduler_worker

    This function starts the scheduler.
    """

    return start_scheduler()
