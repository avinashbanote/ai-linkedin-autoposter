from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from app.db.database import Base


class User(Base):

    __tablename__ = "users"

    # ======================================================
    # ID
    # ======================================================

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    # ======================================================
    # USER INFORMATION
    # ======================================================

    name = Column(
        String(255),
        nullable=False,
    )

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    # ======================================================
    # AUTHENTICATION
    # ======================================================

    hashed_password = Column(
        "password_hash",
        String(255),
        nullable=False,
    )

    # ======================================================
    # LINKEDIN
    # ======================================================

    linkedin_id = Column(
        String(255),
        nullable=True,
    )

    linkedin_access_token = Column(
        String(2000),
        nullable=True,
    )

    linkedin_refresh_token = Column(
        String(2000),
        nullable=True,
    )

    # ======================================================
    # POSTS
    # ======================================================

    posts = relationship(
        "Post",
        back_populates="user",
        cascade="all, delete",
    )