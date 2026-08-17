import sys

from app.celery_app import celery

if __name__ == "__main__":
    celery.worker_main(
        ["worker"] + sys.argv[1:]
    )