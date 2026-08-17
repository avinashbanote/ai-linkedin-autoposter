from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.article import Article
from app.schemas.article import ArticleResponse
from app.services.rss_service import fetch_articles


router = APIRouter(
    prefix="/api/v1/rss",
    tags=["RSS News"],
)


@router.get("/fetch")
def fetch_news(
    db: Session = Depends(get_db),
):
    return fetch_articles(db)


@router.get(
    "/articles",
    response_model=list[ArticleResponse],
)
def get_articles(
    db: Session = Depends(get_db),
):
    articles = (
        db.query(Article)
        .order_by(Article.id.desc())
        .all()
    )

    return articles