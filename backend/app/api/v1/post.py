from datetime import datetime

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from sqlalchemy.orm import Session

from app.db.session import get_db

from app.schemas.post import (
    PostCreate,
    PostUpdate,
    PostResponse,
)

from app.services.post_service import (
    create_post,
    get_posts,
    update_post,
    delete_post,
)

from app.services.linkedin_service import (
    LinkedInService,
)

from app.models.user import User
from app.models.post import Post

from app.auth.dependencies import (
    get_current_user,
)


router = APIRouter(
    prefix="/api/v1/posts",
    tags=["Posts"],
)


# ==========================================================
# GENERATE & SAVE DRAFT
# ==========================================================

@router.post(
    "/generate",
    response_model=PostResponse,
)
def generate_post(
    request: PostCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):

    return create_post(
        db=db,
        user_id=current_user.id,
        article_id=request.article_id,
    )


# ==========================================================
# GET ALL POSTS
# ==========================================================

@router.get(
    "/",
    response_model=list[PostResponse],
)
def list_posts(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):

    return get_posts(
        db=db,
        user_id=current_user.id,
    )


# ==========================================================
# GET SINGLE POST
# ==========================================================

@router.get(
    "/{post_id}",
    response_model=PostResponse,
)
def get_single_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):

    post = (
        db.query(Post)
        .filter(
            Post.id == post_id,
            Post.user_id == current_user.id,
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
# UPDATE POST
# ==========================================================

@router.put(
    "/{post_id}",
    response_model=PostResponse,
)
def edit_post(
    post_id: int,
    request: PostUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):

    post = (
        db.query(Post)
        .filter(
            Post.id == post_id,
            Post.user_id == current_user.id,
        )
        .first()
    )

    if not post:

        raise HTTPException(
            status_code=404,
            detail="Post not found",
        )

    return update_post(
        db=db,
        post_id=post_id,
        user_id=current_user.id,
        edited_text=request.edited_text,
    )


# ==========================================================
# DELETE POST
# ==========================================================

@router.delete(
    "/{post_id}"
)
def remove_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):

    post = (
        db.query(Post)
        .filter(
            Post.id == post_id,
            Post.user_id == current_user.id,
        )
        .first()
    )

    if not post:

        raise HTTPException(
            status_code=404,
            detail="Post not found",
        )

    delete_post(
        db=db,
        post_id=post_id,
        user_id=current_user.id,
    )

    return {
        "success": True,
        "message": "Post deleted successfully",
    }


# ==========================================================
# PUBLISH TO LINKEDIN
# ==========================================================

@router.post(
    "/{post_id}/publish"
)
def publish_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):

    # ------------------------------------------------------
    # Find current user's post
    # ------------------------------------------------------

    post = (
        db.query(Post)
        .filter(
            Post.id == post_id,
            Post.user_id == current_user.id,
        )
        .first()
    )

    if not post:

        raise HTTPException(
            status_code=404,
            detail="Post not found",
        )

    # ------------------------------------------------------
    # Check LinkedIn connection
    # ------------------------------------------------------

    if not current_user.linkedin_access_token:

        raise HTTPException(
            status_code=400,
            detail="LinkedIn account not connected",
        )

    # ------------------------------------------------------
    # Get LinkedIn profile
    # ------------------------------------------------------

    try:

        profile = LinkedInService.get_profile(
            current_user.linkedin_access_token
        )

    except Exception as exc:

        raise HTTPException(
            status_code=400,
            detail=(
                "Unable to connect to LinkedIn: "
                f"{str(exc)}"
            ),
        )

    linkedin_person_id = profile.get(
        "sub"
    )

    if not linkedin_person_id:

        raise HTTPException(
            status_code=400,
            detail=(
                "Unable to fetch LinkedIn profile ID"
            ),
        )

    author_urn = (
        f"urn:li:person:{linkedin_person_id}"
    )

    # ------------------------------------------------------
    # Get post text
    # ------------------------------------------------------

    text = (
        post.edited_text
        or post.generated_text
        or ""
    ).strip()

    if not text:

        raise HTTPException(
            status_code=400,
            detail="Post text is empty",
        )

    # ------------------------------------------------------
    # Get image
    #
    # Existing posts without image_url continue to work.
    # ------------------------------------------------------

    image_url = getattr(
        post,
        "image_url",
        None,
    )

    if image_url:

        image_url = image_url.strip()

        if not image_url:

            image_url = None

    print("=" * 70)
    print("LINKEDIN PUBLISH REQUEST")
    print("POST ID       :", post.id)
    print("USER ID       :", current_user.id)
    print("TEXT LENGTH   :", len(text))
    print("IMAGE URL     :", image_url)
    print("HAS IMAGE     :", bool(image_url))
    print("AUTHOR URN    :", author_urn)
    print("=" * 70)

    # ------------------------------------------------------
    # Mark as publishing
    # ------------------------------------------------------

    post.status = "publishing"

    db.commit()
    db.refresh(post)

    # ------------------------------------------------------
    # Publish text + optional image
    # ------------------------------------------------------

    try:

        response = LinkedInService.create_post(
            access_token=(
                current_user.linkedin_access_token
            ),
            author_urn=author_urn,
            text=text,
            image_url=image_url,
        )

        # --------------------------------------------------
        # Save successful result
        # --------------------------------------------------

        post.status = "published"

        post.published_time = datetime.utcnow()

        if isinstance(response, dict):

            post.linkedin_post_id = (
                response.get("id")
                or response.get(
                    "linkedin_post_id"
                )
                or response.get(
                    "post_id"
                )
            )

        db.commit()
        db.refresh(post)

        print("=" * 70)
        print("LINKEDIN PUBLISH SUCCESS")
        print("POST ID       :", post.id)
        print(
            "LINKEDIN ID   :",
            post.linkedin_post_id,
        )
        print("HAS IMAGE     :", bool(image_url))
        print("=" * 70)

        return {
            "success": True,
            "message": (
                "Post published successfully."
            ),
            "post": post,
            "linkedin_response": response,
        }

    except Exception as exc:

        db.rollback()

        # Reload the post after rollback
        post = (
            db.query(Post)
            .filter(
                Post.id == post_id,
                Post.user_id == current_user.id,
            )
            .first()
        )

        if post:

            post.status = "failed"

            db.commit()

        print("=" * 70)
        print("LINKEDIN PUBLISH FAILED")
        print("POST ID :", post_id)
        print("ERROR   :", str(exc))
        print("=" * 70)

        raise HTTPException(
            status_code=400,
            detail=(
                "LinkedIn publishing failed: "
                f"{str(exc)}"
            ),
        )