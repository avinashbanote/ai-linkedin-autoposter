from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import Base, engine

# ==========================================================
# API ROUTERS
# ==========================================================

from app.api.v1.ai import router as ai_router
from app.api.v1.auth import router as auth_router
from app.api.v1.automation import router as automation_router
from app.api.v1.linkedin import router as linkedin_router
from app.api.v1.post import router as posts_router
from app.api.v1.rss import router as rss_router
from app.api.v1.scheduler import router as scheduler_router

# ==========================================================
# SCHEDULER WORKER
# ==========================================================

from app.services.scheduler_worker import start_scheduler_worker


# ==========================================================
# DATABASE INITIALIZATION
# ==========================================================

Base.metadata.create_all(bind=engine)


# ==========================================================
# FASTAPI APPLICATION
# ==========================================================

app = FastAPI(
    title="AI LinkedIn AutoPoster",
    description=(
        "AI-powered LinkedIn content generation, "
        "scheduling and automatic publishing system."
    ),
    version="1.0.0",
)


# ==========================================================
# CORS CONFIGURATION
# ==========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================================
# REGISTER API ROUTERS
# ==========================================================

app.include_router(ai_router)
app.include_router(auth_router)
app.include_router(automation_router)
app.include_router(linkedin_router)
app.include_router(posts_router)
app.include_router(rss_router)
app.include_router(scheduler_router)


# ==========================================================
# ROOT ENDPOINT
# ==========================================================

@app.get("/")
def root():
    return {
        "message": "AI LinkedIn AutoPoster API is running",
        "status": "success",
        "docs": "/docs",
    }


# ==========================================================
# HEALTH CHECK
# ==========================================================

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AI LinkedIn AutoPoster",
    }


# ==========================================================
# APPLICATION STARTUP
# ==========================================================

@app.on_event("startup")
def startup_event():
    print("=" * 60)
    print("APPLICATION STARTING")
    print("=" * 60)

    print("Database initialized")
    print("API routers loaded")
    print("Starting scheduler worker...")

    try:
        start_scheduler_worker()

        print("Scheduler worker started successfully")

    except Exception as e:
        print("=" * 60)
        print("SCHEDULER START ERROR")
        print("ERROR:", str(e))
        print("=" * 60)

    print("=" * 60)
    print("APPLICATION STARTUP COMPLETE")
    print("=" * 60)


# ==========================================================
# APPLICATION SHUTDOWN
# ==========================================================

@app.on_event("shutdown")
def shutdown_event():
    print("=" * 60)
    print("APPLICATION SHUTDOWN")
    print("=" * 60)