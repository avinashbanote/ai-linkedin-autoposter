from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from jose import jwt, JWTError

from app.db.session import get_db
from app.models.user import User
from app.core.config import settings
from app.services.linkedin_service import LinkedInService
from app.auth.dependencies import get_current_user


router = APIRouter(
    prefix="/api/v1/linkedin",
    tags=["LinkedIn"],
)


# ===========================================================
# START LINKEDIN OAUTH
# ===========================================================

@router.get("/login")
def linkedin_login(
    current_user: User = Depends(get_current_user),
):
    """
    Start LinkedIn OAuth for the currently authenticated
    application user.

    IMPORTANT:
    The frontend must call this endpoint using the application's
    JWT Bearer token.

    This endpoint returns the LinkedIn authorization URL.
    The frontend then redirects the browser to that URL.
    """

    print("=" * 60)
    print("LINKEDIN LOGIN STARTED")
    print("APPLICATION USER ID :", current_user.id)
    print("APPLICATION EMAIL   :", current_user.email)
    print("=" * 60)

    # -------------------------------------------------------
    # Create secure OAuth state
    # -------------------------------------------------------

    state_token = jwt.encode(
        {
            "sub": str(current_user.id),
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    # -------------------------------------------------------
    # Generate LinkedIn authorization URL
    # -------------------------------------------------------

    authorization_url = LinkedInService.get_authorization_url(
        state_token
    )

    print("LINKEDIN AUTH URL GENERATED")
    print("=" * 60)

    # -------------------------------------------------------
    # Return URL to frontend
    # -------------------------------------------------------

    return {
        "authorization_url": authorization_url
    }


# ===========================================================
# LINKEDIN CALLBACK
# ===========================================================

@router.get("/callback")
def linkedin_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db),
):
    """
    LinkedIn redirects here after the user clicks Allow.

    The application JWT is NOT required here.

    The user identity is recovered from the signed OAuth
    state token.
    """

    print("=" * 60)
    print("LINKEDIN CALLBACK HIT")
    print("CODE RECEIVED :", bool(code))
    print("STATE RECEIVED:", bool(state))
    print("=" * 60)

    try:

        # ---------------------------------------------------
        # Decode OAuth state
        # ---------------------------------------------------

        payload = jwt.decode(
            state,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )

        user_id = int(payload["sub"])

        print("APPLICATION USER ID:", user_id)

        # ---------------------------------------------------
        # Find application user
        # ---------------------------------------------------

        current_user = (
            db.query(User)
            .filter(User.id == user_id)
            .first()
        )

        if current_user is None:
            raise HTTPException(
                status_code=401,
                detail="User not found",
            )

        # ---------------------------------------------------
        # Exchange authorization code for LinkedIn token
        # ---------------------------------------------------

        print("EXCHANGING LINKEDIN CODE FOR ACCESS TOKEN...")

        token_data = LinkedInService.get_access_token(
            code
        )

        access_token = token_data.get(
            "access_token"
        )

        if not access_token:
            raise HTTPException(
                status_code=400,
                detail="LinkedIn did not return an access token",
            )

        # ---------------------------------------------------
        # Get LinkedIn profile
        # ---------------------------------------------------

        print("FETCHING LINKEDIN PROFILE...")

        profile = LinkedInService.get_profile(
            access_token
        )

        linkedin_id = profile.get("sub")

        if not linkedin_id:
            raise HTTPException(
                status_code=400,
                detail="Unable to fetch LinkedIn profile ID",
            )

        # ---------------------------------------------------
        # Save LinkedIn credentials
        # ---------------------------------------------------

        current_user.linkedin_access_token = access_token

        # Your current User model must have this column if
        # you want to save refresh tokens.
        #
        # We safely check for the attribute so the OAuth flow
        # still works with your current database/model.

        if hasattr(
            current_user,
            "linkedin_refresh_token",
        ):
            current_user.linkedin_refresh_token = (
                token_data.get("refresh_token")
            )

        current_user.linkedin_id = linkedin_id

        db.commit()
        db.refresh(current_user)

        print("=" * 60)
        print("LINKEDIN CONNECTED SUCCESSFULLY")
        print("APPLICATION USER :", current_user.id)
        print("LINKEDIN ID       :", linkedin_id)
        print("=" * 60)

        # ---------------------------------------------------
        # Redirect back to frontend
        # ---------------------------------------------------

        return RedirectResponse(
            url="http://localhost:5173/linkedin"
        )

    except JWTError:

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired LinkedIn OAuth state",
        )

    except HTTPException:

        raise

    except Exception as e:

        import traceback

        traceback.print_exc()

        raise HTTPException(
            status_code=400,
            detail=f"LinkedIn connection failed: {str(e)}",
        )


# ===========================================================
# LINKEDIN STATUS
# ===========================================================

@router.get("/status")
def linkedin_status(
    current_user: User = Depends(get_current_user),
):
    """
    Return LinkedIn connection status for the logged-in
    application user.
    """

    connected = bool(
        current_user.linkedin_access_token
        and current_user.linkedin_id
    )

    return {
        "connected": connected,
        "linkedin_id": current_user.linkedin_id,
    }


# ===========================================================
# DISCONNECT LINKEDIN
# ===========================================================

@router.delete("/disconnect")
def disconnect_linkedin(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Disconnect LinkedIn from the currently logged-in
    application user.
    """

    current_user.linkedin_access_token = None
    current_user.linkedin_id = None

    if hasattr(
        current_user,
        "linkedin_refresh_token",
    ):
        current_user.linkedin_refresh_token = None

    db.commit()
    db.refresh(current_user)

    return {
        "success": True,
        "message": "LinkedIn account disconnected successfully",
    }