from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ArticleResponse(BaseModel):
    id: int
    title: str
    link: str
    summary: str | None = None
    content: str | None = None
    source: str | None = None
    published_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)