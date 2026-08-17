from datetime import datetime

from app.celery_app import celery
from app.db.database import SessionLocal
from app.models.post import Post


@celery.task(name="app.tasks.publish_task.publish_post")
def publish_post(post_id: int):

    db = SessionLocal()

    try:
        post = (
            db.query(Post)
            .filter(Post.id == post_id)
            .first()
        )

        if not post:
            print(f"Post {post_id} not found")
            return

        print("=" * 60)
        print("Publishing LinkedIn Post")
        print(f"Post ID : {post.id}")
        print(f"Content : {post.edited_text or post.generated_text}")
        print("=" * 60)

        # Later this is where the LinkedIn API call will go.

        post.status = "Published"
        post.published_time = datetime.utcnow()

        db.commit()

        print(f"Post {post.id} published successfully")

    except Exception as e:

        db.rollback()

        print("Publish Error:", str(e))

        if post:
            post.status = "Failed"
            db.commit()

    finally:
        db.close()