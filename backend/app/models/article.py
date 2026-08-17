from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class Article(Base):
    __tablename__ = "articles"

    # ==========================================================
    # PRIMARY KEY
    # ==========================================================

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    # ==========================================================
    # ARTICLE INFORMATION
    # ==========================================================

    title = Column(
        String(500),
        nullable=False,
    )

    link = Column(
        String(1000),
        unique=True,
        index=True,
        nullable=False,
    )

    summary = Column(
        Text,
        nullable=True,
    )

    content = Column(
        Text,
        nullable=True,
    )

    source = Column(
        String(255),
        nullable=True,
    )

    # ==========================================================
    # IMAGE
    # ==========================================================

    image_url = Column(
        String(2000),
        nullable=True,
    )

    # ==========================================================
    # DATES
    # ==========================================================

    published_at = Column(
        DateTime,
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # ==========================================================
    # RELATIONSHIPS
    # ==========================================================

    posts = relationship(
        "Post",
        back_populates="article",
        cascade="all, delete",
    )