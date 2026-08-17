from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)

from sqlalchemy.orm import relationship

from app.db.database import Base


class Post(Base):
    __tablename__ = "posts"

    # ==========================================================
    # PRIMARY KEY
    # ==========================================================

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    # ==========================================================
    # FOREIGN KEYS
    # ==========================================================

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
    )

    article_id = Column(
        Integer,
        ForeignKey("articles.id"),
        nullable=True,
    )

    # ==========================================================
    # POST CONTENT
    # ==========================================================

    generated_text = Column(
        Text,
        nullable=True,
    )

    edited_text = Column(
        Text,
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
    # STATUS
    # ==========================================================

    status = Column(
        String(50),
        default="draft",
        nullable=False,
    )

    # ==========================================================
    # SCHEDULER
    # ==========================================================

    scheduled_time = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ==========================================================
    # PUBLISHED INFORMATION
    # ==========================================================

    published_time = Column(
        DateTime,
        nullable=True,
    )

    linkedin_post_id = Column(
        String(255),
        nullable=True,
    )

    # ==========================================================
    # CREATED AT
    # ==========================================================

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    # ==========================================================
    # RELATIONSHIPS
    # ==========================================================

    user = relationship(
        "User",
        back_populates="posts",
    )

    article = relationship(
        "Article",
        back_populates="posts",
    )