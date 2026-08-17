import os
import re
from pathlib import Path
from typing import Optional

import requests


# ==========================================================
# CONFIGURATION
# ==========================================================

STABILITY_API_URL = (
    "https://api.stability.ai/v2beta/stable-image/generate/core"
)

BACKEND_DIR = Path(__file__).resolve().parents[2]

IMAGE_DIRECTORY = (
    BACKEND_DIR / "generated_images"
)

IMAGE_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True,
)

REQUEST_TIMEOUT = 120


# ==========================================================
# API KEY
# ==========================================================

def get_stability_api_key() -> str:
    """
    Get Stability AI API key from environment variable.
    """

    api_key = os.getenv(
        "STABILITY_API_KEY"
    )

    if not api_key:

        raise RuntimeError(
            "STABILITY_API_KEY environment variable "
            "is not configured."
        )

    return api_key.strip()


# ==========================================================
# CLEAN FILENAME
# ==========================================================

def create_safe_filename(
    title: str,
) -> str:
    """
    Convert article title into a safe filename.
    """

    filename = (
        title
        or "linkedin_image"
    ).strip()

    filename = re.sub(
        r"[^\w\s-]",
        "",
        filename,
    )

    filename = re.sub(
        r"\s+",
        "_",
        filename,
    )

    filename = filename[:100]

    if not filename:

        filename = "linkedin_image"

    return filename


# ==========================================================
# BUILD IMAGE PROMPT
# ==========================================================

def build_image_prompt(
    title: str,
    summary: str,
) -> str:
    """
    Build a professional visual prompt for LinkedIn.

    The image should communicate the topic visually rather
    than simply putting the article text onto the image.
    """

    clean_title = (
        title or ""
    ).strip()

    clean_summary = (
        summary or ""
    ).strip()

    prompt = f"""
Create a professional editorial technology image
for a LinkedIn post.

Topic:
{clean_title}

Context:
{clean_summary}

Visual requirements:

- Professional technology-news editorial style
- Modern and realistic visual composition
- Suitable for a LinkedIn professional audience
- Strong central visual subject related to the topic
- Clean modern background
- Premium photography / digital editorial aesthetic
- Professional lighting
- High visual quality
- Clear composition
- Visually engaging without being sensational
- No logos
- No brand trademarks
- No watermark
- No readable text
- No captions
- No letters
- No UI screenshots
- No unnecessary decorative elements

The image should communicate the main idea of the
technology news story visually.
""".strip()

    return prompt


# ==========================================================
# GENERATE LINKEDIN IMAGE
# ==========================================================

def generate_linkedin_image(
    title: str,
    summary: str,
) -> dict:
    """
    Generate a LinkedIn image using Stability AI.

    Returns:

    {
        "success": True,
        "image_path": "...",
        "image_url": "...",
        "prompt": "..."
    }
    """

    print("\n" + "=" * 70)
    print("GENERATING AI LINKEDIN IMAGE")
    print("=" * 70)

    print(
        "TITLE:",
        title,
    )

    print(
        "IMAGE DIRECTORY:",
        IMAGE_DIRECTORY,
    )

    print("=" * 70)

    # ------------------------------------------------------
    # API KEY
    # ------------------------------------------------------

    api_key = get_stability_api_key()

    # ------------------------------------------------------
    # Prompt
    # ------------------------------------------------------

    prompt = build_image_prompt(
        title=title,
        summary=summary,
    )

    print("\n" + "=" * 70)
    print("STABILITY AI IMAGE PROMPT")
    print("=" * 70)

    print(prompt)

    print("=" * 70)

    # ------------------------------------------------------
    # Filename
    # ------------------------------------------------------

    safe_filename = create_safe_filename(
        title
    )

    image_filename = (
        f"{safe_filename}.png"
    )

    image_path = (
        IMAGE_DIRECTORY /
        image_filename
    )

    # ------------------------------------------------------
    # Stability AI headers
    # ------------------------------------------------------

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "image/*",
    }

    # ------------------------------------------------------
    # Request data
    # ------------------------------------------------------

    data = {
        "prompt": prompt,
        "output_format": "png",
        "aspect_ratio": "1:1",
        "style_preset": "photographic",
    }

    # ------------------------------------------------------
    # Generate image
    # ------------------------------------------------------

    try:

        print("\n" + "=" * 70)
        print("CALLING STABILITY AI")
        print("=" * 70)

        response = requests.post(
            STABILITY_API_URL,
            headers=headers,
            files={
                "none": "",
            },
            data=data,
            timeout=REQUEST_TIMEOUT,
        )

    except requests.Timeout:

        raise RuntimeError(
            "Stability AI image generation timed out."
        )

    except requests.RequestException as exc:

        raise RuntimeError(
            "Unable to connect to Stability AI: "
            f"{exc}"
        )

    # ------------------------------------------------------
    # Handle API errors
    # ------------------------------------------------------

    if response.status_code != 200:

        try:

            error_data = (
                response.json()
            )

        except Exception:

            error_data = (
                response.text
            )

        print("\n" + "=" * 70)
        print("STABILITY AI IMAGE GENERATION FAILED")
        print("=" * 70)

        print(
            "STATUS:",
            response.status_code,
        )

        print(
            "ERROR:",
            error_data,
        )

        print("=" * 70)

        if response.status_code == 401:

            raise RuntimeError(
                "Stability AI authentication failed. "
                "Check STABILITY_API_KEY."
            )

        if response.status_code == 403:

            raise RuntimeError(
                "Stability AI rejected the request. "
                "The prompt may have been blocked by "
                "content moderation or the account may "
                "not have permission."
            )

        if response.status_code == 422:

            raise RuntimeError(
                "Stability AI rejected the request because "
                "one or more parameters are invalid."
            )

        if response.status_code == 429:

            raise RuntimeError(
                "Stability AI rate limit exceeded. "
                "Please wait and try again."
            )

        raise RuntimeError(
            "Stability AI image generation failed: "
            f"HTTP {response.status_code} - "
            f"{error_data}"
        )

    # ------------------------------------------------------
    # Validate image response
    # ------------------------------------------------------

    if not response.content:

        raise RuntimeError(
            "Stability AI returned an empty image."
        )

    content_type = (
        response.headers.get(
            "Content-Type",
            "",
        )
        .lower()
    )

    print("\n" + "=" * 70)
    print("STABILITY AI IMAGE GENERATED")
    print("=" * 70)

    print(
        "CONTENT TYPE:",
        content_type,
    )

    print(
        "IMAGE SIZE:",
        len(response.content),
        "bytes",
    )

    print("=" * 70)

    # ------------------------------------------------------
    # Save image
    # ------------------------------------------------------

    try:

        with open(
            image_path,
            "wb",
        ) as image_file:

            image_file.write(
                response.content
            )

    except OSError as exc:

        raise RuntimeError(
            "Unable to save generated image: "
            f"{exc}"
        )

    # ------------------------------------------------------
    # Verify file
    # ------------------------------------------------------

    if not image_path.exists():

        raise RuntimeError(
            "Image generation succeeded but "
            "the image file was not created."
        )

    if image_path.stat().st_size == 0:

        raise RuntimeError(
            "Generated image file is empty."
        )

    # ------------------------------------------------------
    # Relative image URL
    # ------------------------------------------------------

    image_url = (
        f"/generated_images/"
        f"{image_filename}"
    )

    # ------------------------------------------------------
    # Success
    # ------------------------------------------------------

    print("\n" + "=" * 70)
    print("LINKEDIN IMAGE SAVED SUCCESSFULLY")
    print("=" * 70)

    print(
        "IMAGE PATH:",
        image_path,
    )

    print(
        "IMAGE URL:",
        image_url,
    )

    print(
        "IMAGE SIZE:",
        image_path.stat().st_size,
        "bytes",
    )

    print("=" * 70)

    return {
        "success": True,
        "image_path": str(
            image_path
        ),
        "image_url": image_url,
        "prompt": prompt,
    }


# ==========================================================
# OPTIONAL HELPER
# ==========================================================

def image_exists(
    image_url: Optional[str],
) -> bool:
    """
    Check whether a generated local image exists.
    """

    if not image_url:

        return False

    if not image_url.startswith(
        "/generated_images/"
    ):

        return False

    filename = image_url.split(
        "/generated_images/",
        1,
    )[1]

    path = (
        IMAGE_DIRECTORY /
        filename
    )

    return (
        path.exists()
        and path.is_file()
        and path.stat().st_size > 0
    )