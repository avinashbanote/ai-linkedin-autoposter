from pydantic import BaseModel


class GenerateRequest(BaseModel):
    article_id: int


class GenerateResponse(BaseModel):
    article_id: int
    generated_post: str