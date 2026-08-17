from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.article import Article
from app.services.ai_service import generate_post

router = APIRouter(
    prefix="/api/v1/ai",
    tags=["AI Generator"],
)


@router.post("/generate")
def generate(article_id: int, db: Session = Depends(get_db)):
    article = (
        db.query(Article)
        .filter(Article.id == article_id)
        .first()
    )

    if not article:
        raise HTTPException(
            status_code=404,
            detail="Article not found",
        )

    result = generate_post(
        title=article.title,
        summary=article.summary or "",
        source=article.source or "",
    )

    return {
        "article_id": article.id,
        "generated_post": result["generated_post"],
    }