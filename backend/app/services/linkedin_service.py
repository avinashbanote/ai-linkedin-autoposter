import mimetypes
from urllib.parse import urlencode

import requests

from app.core.config import settings


LINKEDIN_OAUTH_URL = (
    "https://www.linkedin.com/oauth/v2/authorization"
)

LINKEDIN_TOKEN_URL = (
    "https://www.linkedin.com/oauth/v2/accessToken"
)

LINKEDIN_USERINFO_URL = (
    "https://api.linkedin.com/v2/userinfo"
)

LINKEDIN_POSTS_URL = (
    "https://api.linkedin.com/rest/posts"
)

LINKEDIN_IMAGES_URL = (
    "https://api.linkedin.com/rest/images"
)

LINKEDIN_VERSION = "202607"


class LinkedInService:

    # ==========================================================
    # COMMON HEADERS
    # ==========================================================

    @staticmethod
    def _headers(
        access_token: str,
        include_json: bool = False,
    ):
        headers = {
            "Authorization": f"Bearer {access_token}",
            "X-Restli-Protocol-Version": "2.0.0",
            "Linkedin-Version": LINKEDIN_VERSION,
        }

        if include_json:
            headers["Content-Type"] = "application/json"

        return headers

    # ==========================================================
    # LINKEDIN OAUTH AUTHORIZATION URL
    # ==========================================================

    @staticmethod
    def get_authorization_url(state: str) -> str:

        params = {
            "response_type": "code",
            "client_id": settings.LINKEDIN_CLIENT_ID,
            "redirect_uri": settings.LINKEDIN_REDIRECT_URI,
            "scope": (
                "openid profile email "
                "w_member_social"
            ),
            "state": state,
        }

        url = (
            f"{LINKEDIN_OAUTH_URL}"
            f"?{urlencode(params)}"
        )

        print("=" * 70)
        print("LINKEDIN OAUTH CONFIGURATION")
        print("CLIENT ID:", settings.LINKEDIN_CLIENT_ID)
        print(
            "REDIRECT URI:",
            settings.LINKEDIN_REDIRECT_URI,
        )
        print(
            "SCOPES:",
            "openid profile email w_member_social",
        )
        print("=" * 70)

        return url

    # ==========================================================
    # EXCHANGE AUTHORIZATION CODE FOR ACCESS TOKEN
    # ==========================================================

    @staticmethod
    def get_access_token(code: str) -> dict:

        payload = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.LINKEDIN_REDIRECT_URI,
            "client_id": settings.LINKEDIN_CLIENT_ID,
            "client_secret": settings.LINKEDIN_CLIENT_SECRET,
        }

        headers = {
            "Content-Type": (
                "application/x-www-form-urlencoded"
            ),
        }

        print("=" * 70)
        print("REQUESTING LINKEDIN ACCESS TOKEN")
        print(
            "REDIRECT URI:",
            settings.LINKEDIN_REDIRECT_URI,
        )
        print("=" * 70)

        response = requests.post(
            LINKEDIN_TOKEN_URL,
            data=payload,
            headers=headers,
            timeout=30,
        )

        print(
            "TOKEN RESPONSE STATUS:",
            response.status_code,
        )

        if response.status_code >= 400:
            print(
                "TOKEN ERROR:",
                response.text,
            )

        response.raise_for_status()

        data = response.json()

        if not data.get("access_token"):
            raise RuntimeError(
                "LinkedIn response does not "
                "contain access_token"
            )

        return data

    # ==========================================================
    # GET LINKEDIN PROFILE
    # ==========================================================

    @staticmethod
    def get_profile(
        access_token: str,
    ) -> dict:

        if not access_token:
            raise RuntimeError(
                "LinkedIn access token is empty"
            )

        headers = {
            "Authorization": (
                f"Bearer {access_token}"
            ),
        }

        print("=" * 70)
        print("GETTING LINKEDIN USERINFO")
        print("=" * 70)

        response = requests.get(
            LINKEDIN_USERINFO_URL,
            headers=headers,
            timeout=30,
        )

        print(
            "PROFILE RESPONSE STATUS:",
            response.status_code,
        )

        if response.status_code >= 400:
            print(
                "PROFILE ERROR:",
                response.text,
            )

        response.raise_for_status()

        data = response.json()

        if not data.get("sub"):
            raise RuntimeError(
                "LinkedIn userinfo did not return sub"
            )

        return data

    # ==========================================================
    # DOWNLOAD ARTICLE IMAGE
    # ==========================================================

    @staticmethod
    def _download_image(
        image_url: str,
    ):

        if not image_url:
            raise RuntimeError(
                "Image URL is empty"
            )

        print("=" * 70)
        print("DOWNLOADING ARTICLE IMAGE")
        print("IMAGE URL:", image_url)
        print("=" * 70)

        response = requests.get(
            image_url,
            timeout=30,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 "
                    "(Windows NT 10.0; Win64; x64)"
                ),
                "Accept": (
                    "image/avif,image/webp,"
                    "image/apng,image/svg+xml,"
                    "image/*,*/*;q=0.8"
                ),
            },
        )

        response.raise_for_status()

        image_bytes = response.content

        if not image_bytes:
            raise RuntimeError(
                "Downloaded image is empty"
            )

        content_type = (
            response.headers
            .get("Content-Type", "")
            .split(";")[0]
            .lower()
        )

        # ------------------------------------------------------
        # LinkedIn image upload accepts JPEG/PNG.
        # ------------------------------------------------------

        if content_type not in [
            "image/jpeg",
            "image/png",
        ]:

            guessed_type = (
                mimetypes.guess_type(
                    image_url
                )[0]
            )

            if guessed_type in [
                "image/jpeg",
                "image/png",
            ]:

                content_type = guessed_type

            else:

                # JPEG magic bytes
                if image_bytes.startswith(
                    b"\xff\xd8\xff"
                ):
                    content_type = "image/jpeg"

                # PNG magic bytes
                elif image_bytes.startswith(
                    b"\x89PNG\r\n\x1a\n"
                ):
                    content_type = "image/png"

                else:
                    raise RuntimeError(
                        "LinkedIn requires a JPEG "
                        "or PNG image, but the "
                        "article image could not "
                        "be identified as JPEG/PNG."
                    )

        print(
            "IMAGE CONTENT TYPE:",
            content_type,
        )

        print(
            "IMAGE SIZE:",
            len(image_bytes),
            "bytes",
        )

        return image_bytes, content_type

    # ==========================================================
    # UPLOAD IMAGE TO LINKEDIN
    # ==========================================================

    @staticmethod
    def upload_image(
        access_token: str,
        author_urn: str,
        image_url: str,
    ) -> str:

        if not access_token:
            raise RuntimeError(
                "LinkedIn access token is missing"
            )

        if not author_urn:
            raise RuntimeError(
                "LinkedIn author URN is missing"
            )

        if not image_url:
            raise RuntimeError(
                "Image URL is missing"
            )

        image_bytes, content_type = (
            LinkedInService._download_image(
                image_url
            )
        )

        # ------------------------------------------------------
        # STEP 1: INITIALIZE IMAGE UPLOAD
        # ------------------------------------------------------

        initialize_url = (
            f"{LINKEDIN_IMAGES_URL}"
            "?action=initializeUpload"
        )

        initialize_payload = {
            "initializeUploadRequest": {
                "owner": author_urn,
            }
        }

        initialize_headers = (
            LinkedInService._headers(
                access_token,
                include_json=True,
            )
        )

        print("=" * 70)
        print("INITIALIZING LINKEDIN IMAGE UPLOAD")
        print("OWNER:", author_urn)
        print("=" * 70)

        response = requests.post(
            initialize_url,
            json=initialize_payload,
            headers=initialize_headers,
            timeout=30,
        )

        print(
            "IMAGE INITIALIZE STATUS:",
            response.status_code,
        )

        if response.status_code >= 400:
            print(
                "IMAGE INITIALIZE ERROR:",
                response.text,
            )

        response.raise_for_status()

        data = response.json()

        value = data.get("value") or {}

        upload_url = value.get(
            "uploadUrl"
        )

        image_urn = value.get(
            "image"
        )

        if not upload_url:
            raise RuntimeError(
                "LinkedIn did not return an "
                "image upload URL"
            )

        if not image_urn:
            raise RuntimeError(
                "LinkedIn did not return an "
                "image URN"
            )

        print(
            "IMAGE URN:",
            image_urn,
        )

        # ------------------------------------------------------
        # STEP 2: UPLOAD IMAGE BINARY
        # ------------------------------------------------------

        upload_headers = {
            "Authorization": (
                f"Bearer {access_token}"
            ),
            "Content-Type": content_type,
        }

        print("=" * 70)
        print("UPLOADING IMAGE BINARY TO LINKEDIN")
        print("=" * 70)

        upload_response = requests.put(
            upload_url,
            data=image_bytes,
            headers=upload_headers,
            timeout=60,
        )

        print(
            "IMAGE UPLOAD STATUS:",
            upload_response.status_code,
        )

        if upload_response.status_code >= 400:
            print(
                "IMAGE UPLOAD ERROR:",
                upload_response.text,
            )

        upload_response.raise_for_status()

        print("=" * 70)
        print("LINKEDIN IMAGE UPLOAD COMPLETE")
        print("IMAGE URN:", image_urn)
        print("=" * 70)

        return image_urn

    # ==========================================================
    # CREATE LINKEDIN POST
    # ==========================================================

    @staticmethod
    def create_post(
        access_token: str,
        author_urn: str,
        text: str,
        image_url: str | None = None,
    ) -> dict:

        if not access_token:
            raise RuntimeError(
                "LinkedIn access token is missing"
            )

        if not author_urn:
            raise RuntimeError(
                "LinkedIn author URN is missing"
            )

        if not text or not text.strip():
            raise RuntimeError(
                "LinkedIn post text is empty"
            )

        text = text.strip()

        # ------------------------------------------------------
        # BASE POST
        # ------------------------------------------------------

        payload = {
            "author": author_urn,
            "commentary": text,
            "visibility": "PUBLIC",
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": [],
            },
            "lifecycleState": "PUBLISHED",
            "isReshareDisabledByAuthor": False,
        }

        # ------------------------------------------------------
        # IMAGE POST
        # ------------------------------------------------------

        has_image = False

        if image_url:

            print("=" * 70)
            print("IMAGE FOUND FOR LINKEDIN POST")
            print("IMAGE URL:", image_url)
            print("=" * 70)

            image_urn = (
                LinkedInService.upload_image(
                    access_token=access_token,
                    author_urn=author_urn,
                    image_url=image_url,
                )
            )

            payload["content"] = {
                "media": {
                    "title": (
                        "AI Generated LinkedIn Post"
                    ),
                    "id": image_urn,
                }
            }

            has_image = True

            print(
                "LINKEDIN POST IMAGE URN:",
                image_urn,
            )

        else:

            print(
                "NO IMAGE FOUND - "
                "CREATING TEXT-ONLY POST"
            )

        # ------------------------------------------------------
        # CREATE LINKEDIN POST
        # ------------------------------------------------------

        headers = LinkedInService._headers(
            access_token,
            include_json=True,
        )

        print("=" * 70)
        print("CREATING LINKEDIN POST")
        print("AUTHOR:", author_urn)
        print("TEXT LENGTH:", len(text))
        print("HAS IMAGE:", has_image)
        print("ENDPOINT:", LINKEDIN_POSTS_URL)
        print("=" * 70)

        response = requests.post(
            LINKEDIN_POSTS_URL,
            json=payload,
            headers=headers,
            timeout=60,
        )

        print("=" * 70)
        print(
            "LINKEDIN POST STATUS:",
            response.status_code,
        )

        print(
            "LINKEDIN POST BODY:",
            response.text,
        )

        print(
            "LINKEDIN POST ID:",
            response.headers.get(
                "x-restli-id"
            ),
        )

        print("=" * 70)

        response.raise_for_status()

        # ------------------------------------------------------
        # GET LINKEDIN POST ID
        # ------------------------------------------------------

        post_id = response.headers.get(
            "x-restli-id"
        )

        if post_id:

            return {
                "id": post_id,
                "linkedin_post_id": post_id,
                "status_code": response.status_code,
                "has_image": has_image,
            }

        # ------------------------------------------------------
        # JSON RESPONSE
        # ------------------------------------------------------

        if response.text:

            try:

                data = response.json()

                returned_id = (
                    data.get("id")
                    or data.get("post_id")
                )

                return {
                    "id": returned_id,
                    "linkedin_post_id": returned_id,
                    "response": data,
                    "status_code": response.status_code,
                    "has_image": has_image,
                }

            except ValueError:
                pass

        # ------------------------------------------------------
        # SUCCESS WITHOUT POST ID
        # ------------------------------------------------------

        return {
            "message": (
                "LinkedIn post published successfully"
            ),
            "status_code": response.status_code,
            "has_image": has_image,
        }