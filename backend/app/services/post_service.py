from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.post import Post
from app.models.user import User

from app.services.ai_service import generate_post
from app.services.linkedin_formatter import (
    format_linkedin_post,
)
from app.services.image_service import (
    generate_linkedin_image,
)


# ==========================================================
# CREATE POST
# ==========================================================

def create_post(
    db: Session,
    user_id: int,
    article_id: int | None = None,
):
    """
    Create an AI-powered LinkedIn post.

    Flow:

        Article
           ↓
        AI text generation
           ↓
        LinkedIn formatting
           ↓
        Stability AI image generation
           ↓
        Save Post
           ↓
        Draft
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

    # ======================================================
    # STEP 1 — GENERATE AI LINKEDIN TEXT
    # ======================================================

    print("\n" + "=" * 70)
    print("STEP 1: GENERATING AI LINKEDIN POST")
    print("=" * 70)

    print(
        "ARTICLE ID:",
        article.id,
    )

    print(
        "ARTICLE TITLE:",
        article.title,
    )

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

    print(
        "AI TEXT GENERATED:",
        len(generated_text),
        "characters",
    )

    # ======================================================
    # STEP 2 — FORMAT LINKEDIN POST
    # ======================================================

    print("\n" + "=" * 70)
    print("STEP 2: FORMATTING LINKEDIN POST")
    print("=" * 70)

    generated_text = format_linkedin_post(
        generated_text
    )

    if not generated_text:

        raise HTTPException(
            status_code=500,
            detail=(
                "LinkedIn formatter returned "
                "empty post content"
            ),
        )

    print(
        "FORMATTED TEXT LENGTH:",
        len(generated_text),
    )

    # ======================================================
    # STEP 3 — GENERATE STABILITY AI IMAGE
    # ======================================================

    print("\n" + "=" * 70)
    print("STEP 3: GENERATING STABILITY AI IMAGE")
    print("=" * 70)

    generated_image_url = None

    try:

        image_result = generate_linkedin_image(
            title=article.title,
            summary=article.summary or "",
        )

        # --------------------------------------------------
        # Extract generated image URL
        # --------------------------------------------------

        if isinstance(
            image_result,
            dict,
        ):

            generated_image_url = (
                image_result.get(
                    "image_url"
                )
                or image_result.get(
                    "url"
                )
                or image_result.get(
                    "path"
                )
            )

        elif isinstance(
            image_result,
            str,
        ):

            generated_image_url = (
                image_result
            )

        # --------------------------------------------------
        # Validate image
        # --------------------------------------------------

        if not generated_image_url:

            raise RuntimeError(
                "Stability AI returned no image URL."
            )

        print(
            "STABILITY AI IMAGE GENERATED"
        )

        print(
            "GENERATED IMAGE:",
            generated_image_url,
        )

    except Exception as exc:

        print("\n" + "=" * 70)
        print("STABILITY AI IMAGE GENERATION FAILED")
        print("=" * 70)

        print(
            "ERROR:",
            str(exc),
        )

        print("=" * 70)

        # --------------------------------------------------
        # IMPORTANT
        # --------------------------------------------------
        # We do NOT stop post creation.
        #
        # If Stability AI temporarily fails,
        # the post can still be created using
        # the RSS article image if available.
        # --------------------------------------------------

        generated_image_url = (
            article.image_url
        )

        if generated_image_url:

            print(
                "FALLBACK: USING ARTICLE IMAGE"
            )

            print(
                "ARTICLE IMAGE:",
                generated_image_url,
            )

        else:

            print(
                "NO IMAGE AVAILABLE"
            )

    # ======================================================
    # STEP 4 — CREATE DATABASE POST
    # ======================================================

    print("\n" + "=" * 70)
    print("STEP 4: SAVING POST")
    print("=" * 70)

    post = Post(
        user_id=user.id,
        article_id=article.id,

        # --------------------------------------------------
        # AI-generated + formatted LinkedIn text
        # --------------------------------------------------

        generated_text=generated_text,

        # --------------------------------------------------
        # User can edit this later
        # --------------------------------------------------

        edited_text=None,

        # --------------------------------------------------
        # IMPORTANT:
        # Use Stability AI image first.
        # RSS image is fallback.
        # --------------------------------------------------

        image_url=generated_image_url,

        # --------------------------------------------------
        # New posts start as draft
        # --------------------------------------------------

        status="draft",
    )

    db.add(post)

    db.commit()

    db.refresh(post)

    # ======================================================
    # DEBUG INFORMATION
    # ======================================================

    print("\n" + "=" * 70)
    print("POST GENERATED SUCCESSFULLY")
    print("=" * 70)

    print(
        "POST ID:",
        post.id,
    )

    print(
        "USER ID:",
        post.user_id,
    )

    print(
        "ARTICLE ID:",
        post.article_id,
    )

    print(
        "IMAGE URL:",
        post.image_url,
    )

    print(
        "HAS IMAGE:",
        bool(post.image_url),
    )

    print(
        "IMAGE SOURCE:",
        (
            "Stability AI"
            if generated_image_url
            and generated_image_url != article.image_url
            else "Article RSS / fallback"
        ),
    )

    print(
        "TEXT LENGTH:",
        len(generated_text),
    )

    print("=" * 70)

    return post


# ==========================================================
# GET USER POSTS
# ==========================================================

def get_posts(
    db: Session,
    user_id: int,
):
    """
    Return all posts belonging to the authenticated user.
    """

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
    """
    Return one post belonging to the authenticated user.
    """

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
    """
    Update the editable text of a post.

    The generated image is preserved.
    """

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

    # ------------------------------------------------------
    # Validate edited text
    # ------------------------------------------------------

    if (
        not edited_text
        or not edited_text.strip()
    ):

        raise HTTPException(
            status_code=400,
            detail="Post text cannot be empty",
        )

    # ------------------------------------------------------
    # Format edited LinkedIn text
    # ------------------------------------------------------

    post.edited_text = format_linkedin_post(
        edited_text
    )

    # ------------------------------------------------------
    # Preserve workflow status
    # ------------------------------------------------------

    if post.status not in [
        "scheduled",
        "Scheduled",
        "publishing",
        "Publishing",
        "published",
        "Published",
    ]:

        post.status = "draft"

    # ------------------------------------------------------
    # Save
    # ------------------------------------------------------

    db.commit()

    db.refresh(post)

    print("\n" + "=" * 70)
    print("POST UPDATED")
    print("=" * 70)

    print(
        "POST ID:",
        post.id,
    )

    print(
        "IMAGE URL:",
        post.image_url,
    )

    print(
        "STATUS:",
        post.status,
    )

    print("=" * 70)

    return post


# ==========================================================
# DELETE USER POST
# ==========================================================

def delete_post(
    db: Session,
    post_id: int,
    user_id: int,
):
    """
    Delete a post belonging to the authenticated user.
    """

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