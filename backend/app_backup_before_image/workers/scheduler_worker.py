import threading

from app.services.scheduler_worker import (
    start_scheduler_worker,
    is_scheduler_running,
)


# ==========================================================
# SCHEDULER WORKER MANAGER
# ==========================================================

_scheduler_started = False

_scheduler_lock = threading.Lock()


# ==========================================================
# START SCHEDULER
# ==========================================================

def start_scheduler():
    """
    Start the LinkedIn scheduler worker.

    This function is safe to call multiple times.
    Only one worker will be started.
    """

    global _scheduler_started

    with _scheduler_lock:

        # --------------------------------------------------
        # Already Started
        # --------------------------------------------------

        if _scheduler_started:

            if is_scheduler_running():

                print(
                    "[Scheduler Manager] "
                    "Scheduler already running."
                )

                return

            # Worker was marked started but is no longer alive.
            # Allow restart.
            print(
                "[Scheduler Manager] "
                "Previous worker stopped. Restarting..."
            )

            _scheduler_started = False

        # --------------------------------------------------
        # Start Worker
        # --------------------------------------------------

        print(
            "[Scheduler Manager] "
            "Starting LinkedIn scheduler..."
        )

        worker = start_scheduler_worker()

        if worker:

            _scheduler_started = True

            print(
                "[Scheduler Manager] "
                "LinkedIn scheduler started successfully."
            )

        else:

            print(
                "[Scheduler Manager] "
                "Failed to start scheduler."
            )


# ==========================================================
# CHECK STATUS
# ==========================================================

def scheduler_status():
    """
    Returns scheduler worker status.
    """

    running = is_scheduler_running()

    return {
        "started": _scheduler_started,
        "running": running,
    }


# ==========================================================
# AUTO START FUNCTION
# ==========================================================

def initialize_scheduler():
    """
    Initialize the background LinkedIn scheduler.

    Call this function when FastAPI starts.
    """

    print(
        "[Scheduler Manager] "
        "Initializing scheduler..."
    )

    start_scheduler()