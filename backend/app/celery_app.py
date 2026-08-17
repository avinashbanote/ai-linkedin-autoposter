from celery import Celery

celery = Celery(
    "linkedin_autoposter",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
)

celery.conf.update(
    timezone="Asia/Kolkata",
    enable_utc=False,
)

celery.autodiscover_tasks(["app.tasks"])