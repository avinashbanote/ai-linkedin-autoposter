import html
import re
from datetime import datetime
from typing import Optional
from urllib.parse import urljoin

import feedparser
import requests

from sqlalchemy.orm import Session

from app.models.article import Article


RSS_FEEDS = [
    "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml",
    "https://feeds.feedburner.com/TechCrunch/",
    "https://www.theverge.com/rss/index.xml",
]


# ==========================================================
# IMAGE URL VALIDATION
# ==========================================================

def is_valid_image_url(url: Optional[str]) -> bool:
    """
    Check whether a URL looks like a usable image URL.
    """

    if not url:
        return False

    url = url.strip()

    if not url.startswith(("http://", "https://")):
        return False

    # Ignore obvious tracking / placeholder images.
    lowered = url.lower()

    blocked_words = [
        "pixel",
        "tracking",
        "spacer",
        "transparent",
        "placeholder",
        "avatar",
        "logo",
    ]

    if any(word in lowered for word in blocked_words):
        return False

    return True


# ==========================================================
# CLEAN IMAGE URL
# ==========================================================

def clean_image_url(
    url: Optional[str],
    base_url: Optional[str] = None,
) -> Optional[str]:
    """
    Clean and normalize an image URL.
    """

    if not url:
        return None

    url = html.unescape(
        str(url).strip()
    )

    if not url:
        return None

    # Convert relative URLs to absolute URLs.
    if base_url:
        url = urljoin(
            base_url,
            url,
        )

    if not is_valid_image_url(url):
        return None

    return url


# ==========================================================
# EXTRACT IMAGE FROM HTML
# ==========================================================

def extract_image_from_html(
    html_content: Optional[str],
    base_url: Optional[str] = None,
) -> Optional[str]:
    """
    Extract the first useful <img src=""> URL from HTML.
    """

    if not html_content:
        return None

    html_content = html.unescape(
        str(html_content)
    )

    # ------------------------------------------------------
    # Standard src
    # ------------------------------------------------------

    matches = re.findall(
        r'<img[^>]+src=["\']([^"\']+)["\']',
        html_content,
        re.IGNORECASE,
    )

    for url in matches:

        cleaned = clean_image_url(
            url,
            base_url,
        )

        if cleaned:
            return cleaned

    # ------------------------------------------------------
    # Lazy-loaded images
    # ------------------------------------------------------

    lazy_attributes = [
        "data-src",
        "data-original",
        "data-lazy-src",
        "data-image",
        "data-url",
    ]

    for attribute in lazy_attributes:

        pattern = (
            rf'<img[^>]+{attribute}'
            rf'=["\']([^"\']+)["\']'
        )

        matches = re.findall(
            pattern,
            html_content,
            re.IGNORECASE,
        )

        for url in matches:

            cleaned = clean_image_url(
                url,
                base_url,
            )

            if cleaned:
                return cleaned

    # ------------------------------------------------------
    # srcset
    # ------------------------------------------------------

    srcset_matches = re.findall(
        r'srcset=["\']([^"\']+)["\']',
        html_content,
        re.IGNORECASE,
    )

    for srcset in srcset_matches:

        # srcset can contain:
        #
        # image1.jpg 400w,
        # image2.jpg 800w
        #

        candidates = srcset.split(",")

        # Prefer the last/largest candidate.
        for candidate in reversed(candidates):

            candidate = candidate.strip()

            if not candidate:
                continue

            url = candidate.split()[0]

            cleaned = clean_image_url(
                url,
                base_url,
            )

            if cleaned:
                return cleaned

    return None


# ==========================================================
# EXTRACT IMAGE FROM RSS ENTRY
# ==========================================================

def extract_image_url(entry) -> Optional[str]:
    """
    Try multiple RSS formats to find an article image.

    Supported:

    - media_content
    - media_thumbnail
    - media:content
    - media:thumbnail
    - enclosure
    - image object
    - links with image MIME types
    - RSS summary
    - RSS description
    - RSS content
    - lazy-loaded HTML images
    - srcset
    """

    # ------------------------------------------------------
    # Base article URL
    # ------------------------------------------------------

    article_url = (
        entry.get("link")
        or ""
    )

    # ------------------------------------------------------
    # media_content
    # ------------------------------------------------------

    media_content = entry.get(
        "media_content"
    )

    if media_content:

        for media in media_content:

            if not isinstance(
                media,
                dict,
            ):
                continue

            url = (
                media.get("url")
                or media.get("href")
            )

            cleaned = clean_image_url(
                url,
                article_url,
            )

            if cleaned:
                return cleaned

    # ------------------------------------------------------
    # media_thumbnail
    # ------------------------------------------------------

    media_thumbnail = entry.get(
        "media_thumbnail"
    )

    if media_thumbnail:

        for media in media_thumbnail:

            if not isinstance(
                media,
                dict,
            ):
                continue

            url = (
                media.get("url")
                or media.get("href")
            )

            cleaned = clean_image_url(
                url,
                article_url,
            )

            if cleaned:
                return cleaned

    # ------------------------------------------------------
    # Enclosures
    # ------------------------------------------------------

    enclosures = entry.get(
        "enclosures"
    )

    if enclosures:

        for enclosure in enclosures:

            if not isinstance(
                enclosure,
                dict,
            ):
                continue

            url = (
                enclosure.get("href")
                or enclosure.get("url")
            )

            media_type = (
                enclosure.get("type")
                or ""
            ).lower()

            if url:

                cleaned = clean_image_url(
                    url,
                    article_url,
                )

                if cleaned and (
                    media_type.startswith(
                        "image/"
                    )
                    or re.search(
                        r"\.(jpg|jpeg|png|webp)"
                        r"(\?.*)?$",
                        cleaned,
                        re.IGNORECASE,
                    )
                ):
                    return cleaned

    # ------------------------------------------------------
    # Entry links
    # ------------------------------------------------------

    links = entry.get(
        "links"
    )

    if links:

        for item in links:

            if not isinstance(
                item,
                dict,
            ):
                continue

            url = (
                item.get("href")
                or item.get("url")
            )

            media_type = (
                item.get("type")
                or ""
            ).lower()

            rel = (
                item.get("rel")
                or ""
            ).lower()

            if not url:
                continue

            if (
                media_type.startswith("image/")
                or rel == "enclosure"
            ):

                cleaned = clean_image_url(
                    url,
                    article_url,
                )

                if cleaned:
                    return cleaned

    # ------------------------------------------------------
    # Image object
    # ------------------------------------------------------

    image = entry.get(
        "image"
    )

    if image:

        if isinstance(
            image,
            dict,
        ):

            url = (
                image.get("href")
                or image.get("url")
            )

            cleaned = clean_image_url(
                url,
                article_url,
            )

            if cleaned:
                return cleaned

        elif isinstance(
            image,
            str,
        ):

            cleaned = clean_image_url(
                image,
                article_url,
            )

            if cleaned:
                return cleaned

    # ------------------------------------------------------
    # RSS HTML content
    # ------------------------------------------------------

    html_fields = [
        "summary",
        "description",
        "content",
    ]

    for field in html_fields:

        value = entry.get(
            field
        )

        # Feedparser content is usually a list.
        if isinstance(
            value,
            list,
        ):

            for item in value:

                if isinstance(
                    item,
                    dict,
                ):

                    html_value = item.get(
                        "value"
                    )

                    image_url = (
                        extract_image_from_html(
                            html_value,
                            article_url,
                        )
                    )

                    if image_url:
                        return image_url

        elif isinstance(
            value,
            str,
        ):

            image_url = (
                extract_image_from_html(
                    value,
                    article_url,
                )
            )

            if image_url:
                return image_url

    # ------------------------------------------------------
    # Some feeds expose media HTML in custom fields.
    # ------------------------------------------------------

    for key, value in entry.items():

        if not isinstance(
            value,
            str,
        ):
            continue

        key_lower = str(
            key
        ).lower()

        if any(
            word in key_lower
            for word in [
                "media",
                "image",
                "thumbnail",
                "content",
                "description",
            ]
        ):

            image_url = (
                extract_image_from_html(
                    value,
                    article_url,
                )
            )

            if image_url:
                return image_url

    return None


# ==========================================================
# OPTIONAL IMAGE VALIDATION
# ==========================================================

def verify_image_url(
    image_url: Optional[str],
) -> Optional[str]:
    """
    Verify that an image URL is reachable.

    This is intentionally lightweight.

    If verification fails, we return None rather than
    breaking the RSS import.
    """

    if not image_url:
        return None

    try:

        response = requests.head(
            image_url,
            timeout=10,
            allow_redirects=True,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 "
                    "(Windows NT 10.0; Win64; x64)"
                ),
            },
        )

        if response.status_code >= 400:

            return None

        content_type = (
            response.headers.get(
                "Content-Type",
                "",
            )
            .lower()
        )

        if content_type.startswith(
            "image/"
        ):

            return image_url

        # Some CDNs don't return a useful HEAD
        # content type. Keep the URL if the
        # extension strongly indicates an image.

        if re.search(
            r"\.(jpg|jpeg|png|webp)"
            r"(\?.*)?$",
            image_url,
            re.IGNORECASE,
        ):

            return image_url

    except Exception:

        # Never allow image verification to
        # break RSS importing.
        pass

    return None


# ==========================================================
# RSS FETCH
# ==========================================================

def fetch_articles(
    db: Session,
):

    added = 0
    updated_images = 0

    for feed_url in RSS_FEEDS:

        print("\n" + "=" * 70)
        print("FETCHING RSS FEED")
        print(
            "URL:",
            feed_url,
        )
        print("=" * 70)

        try:

            feed = feedparser.parse(
                feed_url
            )

        except Exception as exc:

            print(
                f"[RSS] Failed to parse "
                f"{feed_url}: {exc}"
            )

            continue

        if getattr(
            feed,
            "bozo",
            False,
        ):

            print(
                "[RSS] Warning: feedparser "
                "reported a feed parsing issue."
            )

        feed_source = (
            feed.feed.get("title")
            or feed_url
        )

        print(
            "[RSS] SOURCE:",
            feed_source,
        )

        print(
            "[RSS] ENTRIES:",
            len(feed.entries),
        )

        # --------------------------------------------------
        # Process entries
        # --------------------------------------------------

        for entry in feed.entries:

            title = (
                entry.get(
                    "title",
                    "",
                )
                .strip()
            )

            link = (
                entry.get(
                    "link",
                    "",
                )
                .strip()
            )

            if not title or not link:
                continue

            # --------------------------------------------------
            # Extract image BEFORE checking database.
            # This allows existing articles to be repaired.
            # --------------------------------------------------

            image_url = extract_image_url(
                entry
            )

            # --------------------------------------------------
            # Optional image verification.
            #
            # Do NOT make RSS import fail if verification
            # doesn't work.
            # --------------------------------------------------

            if image_url:

                verified_image = (
                    verify_image_url(
                        image_url
                    )
                )

                if verified_image:

                    image_url = verified_image

                else:

                    print(
                        "[RSS] Image found but "
                        "could not be verified:"
                    )

                    print(
                        image_url
                    )

            # --------------------------------------------------
            # Already exists
            # --------------------------------------------------

            existing = (
                db.query(Article)
                .filter(
                    Article.link == link
                )
                .first()
            )

            if existing:

                # ------------------------------------------------
                # IMPORTANT:
                #
                # Existing articles previously had image_url=None.
                # If we now find an image, update the database.
                # ------------------------------------------------

                if (
                    not existing.image_url
                    and image_url
                ):

                    existing.image_url = (
                        image_url
                    )

                    updated_images += 1

                    print(
                        "[RSS] UPDATED ARTICLE IMAGE"
                    )

                    print(
                        "ARTICLE ID:",
                        existing.id,
                    )

                    print(
                        "TITLE:",
                        existing.title,
                    )

                    print(
                        "IMAGE:",
                        image_url,
                    )

                continue

            # --------------------------------------------------
            # Summary
            # --------------------------------------------------

            summary = (
                entry.get(
                    "summary"
                )
                or ""
            )

            # --------------------------------------------------
            # Content
            # --------------------------------------------------

            content = summary

            entry_content = (
                entry.get(
                    "content"
                )
            )

            if entry_content:

                if isinstance(
                    entry_content,
                    list,
                ):

                    content_parts = []

                    for item in entry_content:

                        if isinstance(
                            item,
                            dict,
                        ):

                            value = item.get(
                                "value"
                            )

                            if value:

                                content_parts.append(
                                    value
                                )

                    if content_parts:

                        content = (
                            "\n".join(
                                content_parts
                            )
                        )

                elif isinstance(
                    entry_content,
                    str,
                ):

                    content = entry_content

            # --------------------------------------------------
            # Published date
            # --------------------------------------------------

            published_at = None

            published_parsed = (
                entry.get(
                    "published_parsed"
                )
            )

            if published_parsed:

                try:

                    published_at = datetime(
                        *published_parsed[:6]
                    )

                except Exception:

                    published_at = None

            # --------------------------------------------------
            # Create article
            # --------------------------------------------------

            article = Article(
                title=title,
                link=link,
                summary=summary,
                content=content,
                source=feed_source,
                image_url=image_url,
                published_at=published_at,
            )

            db.add(
                article
            )

            added += 1

            print(
                "\n[RSS] NEW ARTICLE"
            )

            print(
                "TITLE:",
                title,
            )

            print(
                "SOURCE:",
                feed_source,
            )

            print(
                "IMAGE:",
                image_url or "NONE",
            )

    # ------------------------------------------------------
    # Commit all changes
    # ------------------------------------------------------

    db.commit()

    print("\n" + "=" * 70)
    print("RSS SYNC COMPLETED")
    print("=" * 70)

    print(
        "NEW ARTICLES:",
        added,
    )

    print(
        "IMAGES UPDATED:",
        updated_images,
    )

    print("=" * 70)

    return {
        "message": "RSS Sync Completed",
        "new_articles": added,
        "updated_images": updated_images,
    }