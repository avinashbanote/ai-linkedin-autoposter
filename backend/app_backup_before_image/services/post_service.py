from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.post import Post
from app.models.user import User

from app.services.ai_service import generate_post


# ==========================================================
# CREATE POST
# ==========================================================

def create_post(
    db: Session,
    user_id: int,
    article_id: int | None = None,
):
    """
    Generate an AI LinkedIn post and save it as a draft.

    The post is associated with the authenticated user.
    The article image is copied into the post.
    """

    # ------------------------------------------------------
    # Find user
    # ------------------------------------------------------

    user = (
        db.query(User)
        .filter(
            User.id == user_id
        )
        .first()
    )

    if not user:

        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    # ------------------------------------------------------
    # Article required
    # ------------------------------------------------------

    if article_id is None:

        raise HTTPException(
            status_code=400,
            detail=(
                "Article ID is required "
                "for the current generation flow."
            ),
        )

    # ------------------------------------------------------
    # Find article
    # ------------------------------------------------------

    article = (
        db.query(Article)
        .filter(
            Article.id == article_id
        )
        .first()
    )

    if not article:

        raise HTTPException(
            status_code=404,
            detail="Article not found",
        )

    # ------------------------------------------------------
    # Generate AI post
    # ------------------------------------------------------

    ai_result = generate_post(
        title=article.title,
        summary=article.summary or "",
        source=article.source or "",
    )

    generated_text = (
        ai_result.get(
            "generated_post"
        )
        or ""
    ).strip()

    if not generated_text:

        raise HTTPException(
            status_code=500,
            detail="AI returned empty post content",
        )

    # ------------------------------------------------------
    # Create post
    # ------------------------------------------------------

    post = Post(
        user_id=user.id,
        article_id=article.id,
        generated_text=generated_text,
        edited_text=None,
        image_url=article.image_url,
        status="draft",
    )

    db.add(post)

    db.commit()

    db.refresh(post)

    print("=" * 70)
    print("POST GENERATED")
    print("POST ID:", post.id)
    print("USER ID:", post.user_id)
    print("ARTICLE ID:", post.article_id)
    print("IMAGE:", post.image_url)
    print("TEXT LENGTH:", len(generated_text))
    print("=" * 70)

    return post


# ==========================================================
# GET USER POSTS
# ==========================================================

def get_posts(
    db: Session,
    user_id: int,
):

    return (
        db.query(Post)
        .filter(
            Post.user_id == user_id
        )
        .order_by(
            Post.id.desc()
        )
        .all()
    )


# ==========================================================
# GET SINGLE USER POST
# ==========================================================

def get_post(
    db: Session,
    post_id: int,
    user_id: int,
):

    post = (
        db.query(Post)
        .filter(
            Post.id == post_id,
            Post.user_id == user_id,
        )
        .first()
    )

    if not post:

        raise HTTPException(
            status_code=404,
            detail="Post not found",
        )

    return post


# ==========================================================
# UPDATE USER POST
# ==========================================================

def update_post(
    db: Session,
    post_id: int,
    user_id: int,
    edited_text: str,
):

    post = (
        db.query(Post)
        .filter(
            Post.id == post_id,
            Post.user_id == user_id,
        )
        .first()
    )

    if not post:

        raise HTTPException(
            status_code=404,
            detail="Post not found",
        )

    post.edited_text = (
        edited_text.strip()
    )

    if post.status not in [
        "scheduled",
        "publishing",
        "published",
    ]:

        post.status = "draft"

    db.commit()

    db.refresh(post)

    return post


# ==========================================================
# DELETE USER POST
# ==========================================================

def delete_post(
    db: Session,
    post_id: int,
    user_id: int,
):

    post = (
        db.query(Post)
        .filter(
            Post.id == post_id,
            Post.user_id == user_id,
        )
        .first()
    )

    if not post:

        raise HTTPException(
            status_code=404,
            detail="Post not found",
        )

    db.delete(post)

    db.commit()

    return {
        "message": "Post deleted successfully",
    }