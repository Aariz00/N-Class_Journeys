import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.extensions import db
from backend.models.enums import StaffRole
from backend.models.mixins import Timestamped, UUIDPrimaryKey


class User(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    profile: Mapped["StaffProfile"] = relationship(back_populates="user", uselist=False)


class StaffProfile(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "staff_profiles"
    __table_args__ = (CheckConstraint("role IN ('owner', 'admin_staff', 'operations_staff')", name="ck_staff_profiles_role"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default=StaffRole.OPERATIONS.value, server_default=StaffRole.OPERATIONS.value)
    phone: Mapped[str | None] = mapped_column(String(20))
    user: Mapped[User] = relationship(back_populates="profile")
