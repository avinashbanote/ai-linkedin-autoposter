import time
import threading

from datetime import datetime

from app.db.database import SessionLocal

from app.models.article import Article


# ==========================================================
# RSS CONFIGURATION
# ==========================================================

CHECK_INTERVAL = 300


# ==========================================================
# RSS FEEDS
# ==========================================================

RSS_FEEDS = [
    "https://feeds.feedburner.com/TechCrunch/",
]


# ==========================================================
# IMPORT RSS PARSER
# ==========================================================

try:
    import feedparser
except ImportError:
    feedparser = None


# ==========================================================
# FETCH RSS FEED
# ==========================================================

def fetch_feed(feed_url: str):

    if feedparser is None:

        print("=" * 60)
        print("ERROR: feedparser is not installed")
        print("Run: pip install feedparser")
        print("=" * 60)

        return []

    print("=" * 60)
    print("FETCHING RSS FEED")
    print(feed_url)
    print("=" * 60)

    try:

        feed = feedparser.parse(feed_url)

        articles = []

        for entry in feed.entries:

            title = entry.get(
                "title",
                "",
            ).strip()

            summary = entry.get(
                "summary",
                "",
            ).strip()

            url = entry.get(
                "link",
                "",
            ).strip()

            source = feed.feed.get(
                "title",
                "RSS",
            )

            if not title or not url:
                continue

            published_at = None

            if entry.get("published_parsed"):

                try:

                    published_at = datetime(
                        *entry.published_parsed[:6]
                    )

                except Exception:
                    published_at = None

            articles.append(
                {
                    "title": title,
                    "summary": summary,
                    "source": source,
                    "url": url,
                    "published_at": published_at,
                }
            )

        print(
            f"FOUND {len(articles)} ARTICLE(S)"
        )

        return articles

    except Exception as e:

        print("=" * 60)
        print("RSS FETCH ERROR")
        print("ERROR:", str(e))
        print("=" * 60)

        return []


# ==========================================================
# SAVE NEW ARTICLES
# ==========================================================

def save_articles(
    db,
    articles,
):

    new_count = 0

    for item in articles:

        # --------------------------------------------------
        # Duplicate URL check
        # --------------------------------------------------

        existing = (
            db.query(Article)
            .filter(
                Article.url == item["url"]
            )
            .first()
        )

        if existing:

            print(
                "SKIPPED DUPLICATE:",
                item["title"],
            )

            continue

        # --------------------------------------------------
        # Create Article
        # --------------------------------------------------

        article = Article(
            title=item["title"],
            summary=item["summary"],
            source=item["source"],
            url=item["url"],
            published_at=item["published_at"],
        )

        db.add(article)

        new_count += 1

        print("=" * 60)
        print("NEW ARTICLE SAVED")
        print("TITLE:", item["title"])
        print("URL  :", item["url"])
        print("=" * 60)

    db.commit()

    return new_count


# ==========================================================
# PROCESS RSS FEEDS
# ==========================================================

def process_rss_feeds():

    db = SessionLocal()

    total_new = 0

    try:

        print("=" * 60)
        print("RSS WORKER STARTED CHECK")
        print("=" * 60)

        for feed_url in RSS_FEEDS:

            articles = fetch_feed(
                feed_url
            )

            if not articles:
                continue

            new_count = save_articles(
                db=db,
                articles=articles,
            )

            total_new += new_count

        print("=" * 60)
        print(
            f"RSS WORKER ADDED {total_new} NEW ARTICLE(S)"
        )
        print("=" * 60)

    except Exception as e:

        db.rollback()

        print("=" * 60)
        print("RSS WORKER ERROR")
        print("ERROR:", str(e))
        print("=" * 60)

    finally:

        db.close()


# ==========================================================
# RSS WORKER LOOP
# ==========================================================

def rss_worker_loop():

    print("=" * 60)
    print("RSS AUTOMATION WORKER STARTED")
    print(
        f"CHECK INTERVAL: {CHECK_INTERVAL} SECONDS"
    )
    print("=" * 60)

    while True:

        try:

            process_rss_feeds()

        except Exception as e:

            print("=" * 60)
            print("RSS WORKER LOOP ERROR")
            print("ERROR:", str(e))
            print("=" * 60)

        time.sleep(
            CHECK_INTERVAL
        )


# ==========================================================
# START RSS WORKER
# ==========================================================

def start_rss_worker():

    worker_thread = threading.Thread(
        target=rss_worker_loop,
        daemon=True,
        name="RSSWorker",
    )

    worker_thread.start()

    return worker_thread