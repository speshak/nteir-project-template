"""Note model — a small demo resource showing the standard record pattern.

Every record in this application should follow this shape: a UUID primary
key, created_at/updated_at timestamps, and a user_id foreign key so each
user can only access and modify their own records.
"""

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.extensions import db
from server.models.base import BaseMixin


class Note(BaseMixin, db.Model):
    """A text note owned by a user."""

    __tablename__ = "notes"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")

    user = relationship("User", back_populates="notes")

    def to_dict(self) -> dict:
        """Serialize note to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "content": self.content,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
