import html
import re
from typing import Optional

import feedparser

from sqlalchemy.orm import Session

from app.models.article import Article


RSS_FEEDS = [
    "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml",
    "https://feeds.feedburner.com/TechCrunch/",
    "https://www.theverge.com/rss/index.xml",
]


# ==========================================================
# IMAGE EXTRACTION
# ==========================================================

def extract_image_url(entry) -> Optional[str]:
    """
    Try to find an image URL from a RSS entry.

    Supported sources include:

    - media_content
    - media_thumbnail
    - enclosure
    - image/href
    - HTML <img src="">
    """

    # ------------------------------------------------------
    # media_content
    # ------------------------------------------------------

    media_content = entry.get("media_content")

    if media_content:
        for media in media_content:

            url = media.get("url")

            if url:
                return url.strip()

    # ------------------------------------------------------
    # media_thumbnail
    # ------------------------------------------------------

    media_thumbnail = entry.get("media_thumbnail")

    if media_thumbnail:
        for media in media_thumbnail:

            url = media.get("url")

            if url:
                return url.strip()

    # ------------------------------------------------------
    # enclosure
    # ------------------------------------------------------

    enclosures = entry.get("enclosures")

    if enclosures:

        for enclosure in enclosures:

            url = enclosure.get("href") or enclosure.get("url")

            media_type = (
                enclosure.get("type")
                or ""
            ).lower()

            if url and (
                media_type.startswith("image/")
                or re.search(
                    r"\.(jpg|jpeg|png|gif|webp)(\?.*)?$",
                    url,
                    re.IGNORECASE,
                )
            ):
                return url.strip()

    # ------------------------------------------------------
    # image object
    # ------------------------------------------------------

    image = entry.get("image")

    if image:

        if isinstance(image, dict):

            url = (
                image.get("href")
                or image.get("url")
            )

            if url:
                return url.strip()

    # ------------------------------------------------------
    # HTML content
    # ------------------------------------------------------

    html_content = ""

    for field in [
        "summary",
        "description",
        "content",
    ]:

        value = entry.get(field)

        if isinstance(value, str):
            html_content += " " + value

    if html_content:

        html_content = html.unescape(
            html_content
        )

        match = re.search(
            r'<img[^>]+src=["\']([^"\']+)["\']',
            html_content,
            re.IGNORECASE,
        )

        if match:

            return match.group(1).strip()

    return None


# ==========================================================
# RSS FETCH
# ==========================================================

def fetch_articles(db: Session):

    added = 0

    for feed_url in RSS_FEEDS:

        try:

            feed = feedparser.parse(
                feed_url
            )

        except Exception as exc:

            print(
                f"[RSS] Failed to parse {feed_url}: {exc}"
            )

            continue

        feed_source = (
            feed.feed.get("title")
            or feed_url
        )

        for entry in feed.entries:

            title = (
                entry.get("title", "")
                .strip()
            )

            link = (
                entry.get("link", "")
                .strip()
            )

            if not title or not link:
                continue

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

                # If old article has no image,
                # try to add one now.
                if not existing.image_url:

                    image_url = (
                        extract_image_url(entry)
                    )

                    if image_url:

                        existing.image_url = (
                            image_url
                        )

                continue

            # --------------------------------------------------
            # Summary
            # --------------------------------------------------

            summary = (
                entry.get("summary")
                or ""
            )

            # --------------------------------------------------
            # Content
            # --------------------------------------------------

            content = summary

            entry_content = entry.get(
                "content"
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

                        content = "\n".join(
                            content_parts
                        )

            # --------------------------------------------------
            # Image
            # --------------------------------------------------

            image_url = (
                extract_image_url(entry)
            )

            # --------------------------------------------------
            # Published date
            # --------------------------------------------------

            published_at = None

            published_parsed = (
                entry.get("published_parsed")
            )

            if published_parsed:

                try:

                    from datetime import datetime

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

            db.add(article)

            added += 1

            print(
                "[RSS] NEW ARTICLE"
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
                image_url,
            )

    db.commit()

    return {
        "message": "RSS Sync Completed",
        "new_articles": added,
    }