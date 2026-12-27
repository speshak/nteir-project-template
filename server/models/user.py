"""User model."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.extensions import db
from server.models.base import BaseMixin

if TYPE_CHECKING:
    from server.models.note import Note


class User(BaseMixin, db.Model):
    """Represents an authenticated user."""

    __tablename__ = "users"

    # Generic OAuth2/OIDC identity: the provider family label and the
    # provider's stable `sub` claim, prefixed with the issuer for generic
    # providers (see server.auth._identity_key) since subjects are unique
    # only within an issuer.  Uniqueness is enforced on the pair.
    oauth_provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # 256 (subject) + issuer prefix.
    oauth_sub: Mapped[str | None] = mapped_column(String(512), nullable=True)
    email: Mapped[str | None] = mapped_column(String(256), nullable=True, unique=True)
    display_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(256), nullable=True)

    __table_args__ = (
        db.UniqueConstraint(
            "oauth_provider", "oauth_sub", name="uq_users_oauth_provider_sub"
        ),
    )

    notes: Mapped[list["Note"]] = relationship(
        "Note", back_populates="user", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        """Serialize user to dictionary."""
        return {
            "id": self.id,
            "oauth_provider": self.oauth_provider,
            "oauth_sub": self.oauth_sub,
            "email": self.email,
            "display_name": self.display_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
