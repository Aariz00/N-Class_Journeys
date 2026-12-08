import uuid

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.extensions import db
from backend.models.mixins import Timestamped, UUIDPrimaryKey


class ActivityLog(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "activity_logs"
    __table_args__ = (Index("ix_activity_logs_entity_created", "entity_type", "entity_id", "created_at"),)

    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(36))
    details: Mapped[dict | None] = mapped_column(JSON)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(Text)


class TokenBlocklist(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "token_blocklist"
    __table_args__ = (Index("ix_token_blocklist_expires_at", "expires_at"),)

    jti: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
