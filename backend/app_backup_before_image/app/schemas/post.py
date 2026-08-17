from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# ==========================================================
# CREATE POST
# ==========================================================

class PostCreate(BaseModel):
    article_id: int


# ==========================================================
# UPDATE POST
# ==========================================================

class PostUpdate(BaseModel):
    edited_text: str


# ==========================================================
# POST RESPONSE
# ==========================================================

class PostResponse(BaseModel):
    id: int

    user_id: int

    article_id: Optional[int] = None

    generated_text: Optional[str] = None

    edited_text: Optional[str] = None

    image_url: Optional[str] = None

    status: str

    scheduled_time: Optional[datetime] = None

    published_time: Optional[datetime] = None

    linkedin_post_id: Optional[str] = None

    class Config:
        from_attributes = True