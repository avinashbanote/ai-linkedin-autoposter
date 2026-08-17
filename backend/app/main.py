import os
import threading

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.db.database import Base, engine

# ==========================================================
# API ROUTERS
# ==========================================================

from app.api.v1.auth import router as auth_router
from app.api.v1.ai import router as ai_router
from app.api.v1.automation import router as automation_router
from app.api.v1.linkedin import router as linkedin_router
from app.api.v1.post import router as posts_router
from app.api.v1.rss import router as rss_router
from app.api.v1.scheduler import router as scheduler_router

# ==========================================================
# APP
# ==========================================================

app = FastAPI(
    title="AI LinkedIn AutoPoster",
    description=(
        "AI-powered LinkedIn content generation, "
        "image generation, scheduling and publishing."
    ),
    version="1.0.0",
)

# ==========================================================
# CORS
# ==========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================================
# GENERATED IMAGE DIRECTORY
# ==========================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

GENERATED_IMAGES_DIR = os.path.join(
    BASE_DIR,
    "generated_images",
)

os.makedirs(
    GENERATED_IMAGES_DIR,
    exist_ok=True,
)

# ==========================================================
# STATIC IMAGE FILES
# ==========================================================

app.mount(
    "/generated_images",
    StaticFiles(
        directory=GENERATED_IMAGES_DIR
    ),
    name="generated_images",
)

# ==========================================================
# DATABASE
# ==========================================================

print("=" * 60)
print("APPLICATION STARTING")
print("=" * 60)

try:

    Base.metadata.create_all(
        bind=engine
    )

    print("Database initialized")

except Exception as exc:

    print(
        "Database initialization failed:",
        exc,
    )

# ==========================================================
# API ROUTERS
# ==========================================================

app.include_router(
    auth_router
)

app.include_router(
    ai_router
)

app.include_router(
    automation_router
)

app.include_router(
    linkedin_router
)

app.include_router(
    posts_router
)

app.include_router(
    rss_router
)

app.include_router(
    scheduler_router
)

print("API routers loaded")

# ==========================================================
# SCHEDULER
# ==========================================================

_scheduler_started = False


def start_scheduler_worker():
    """
    Start the LinkedIn scheduler background worker.
    """

    global _scheduler_started

    if _scheduler_started:
        print(
            "Scheduler worker already started."
        )
        return

    try:

        from app.services.scheduler_worker import (
            scheduler_worker,
        )

        thread = threading.Thread(
            target=scheduler_worker,
            daemon=True,
            name="LinkedInSchedulerWorker",
        )

        thread.start()

        _scheduler_started = True

        print(
            "Scheduler worker started successfully"
        )

    except Exception as exc:

        print(
            "Failed to start scheduler worker:",
            exc,
        )


# ==========================================================
# STARTUP
# ==========================================================

@app.on_event("startup")
def startup_event():

    print(
        "Starting scheduler worker..."
    )

    start_scheduler_worker()

    print("=" * 60)
    print("APPLICATION STARTUP COMPLETE")
    print("=" * 60)


# ==========================================================
# ROOT
# ==========================================================

@app.get("/")
def root():

    return {
        "application": "AI LinkedIn AutoPoster",
        "status": "running",
        "version": "1.0.0",
    }


# ==========================================================
# HEALTH CHECK
# ==========================================================

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "database": "connected",
        "scheduler": (
            "running"
            if _scheduler_started
            else "not started"
        ),
    }