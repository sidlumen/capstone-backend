import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import relationship

from .database import Base

story_characters = Table(
    "story_characters",
    Base.metadata,
    Column("story_id", UUID(as_uuid=True), ForeignKey("stories.id"), primary_key=True),
    Column(
        "character_id",
        UUID(as_uuid=True),
        ForeignKey("characters.id"),
        primary_key=True,
    ),
)


class Character(Base):
    __tablename__ = "characters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    role = Column(String(50), nullable=False, default="supporting")
    age = Column(Integer, default=25)
    description = Column(Text, default="")
    backstory = Column(Text, default="")
    traits = Column(ARRAY(String), default=list)
    image_url = Column(String(500), nullable=True)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    stories = relationship(
        "Story", secondary=story_characters, back_populates="characters"
    )


class Story(Base):
    __tablename__ = "stories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(300), nullable=False)
    genre = Column(String(100), nullable=False)
    synopsis = Column(Text, nullable=False)
    acts = Column(Text, default="[]")
    themes = Column(ARRAY(String), default=list)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    characters = relationship(
        "Character", secondary=story_characters, back_populates="stories"
    )
