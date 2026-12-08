import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.extensions import db
from backend.models.enums import EnquiryStatus
from backend.models.mixins import Timestamped, UUIDPrimaryKey


class Enquiry(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "enquiries"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'under_review', 'approved', 'rejected', 'confirmed', 'cancelled')", name="ck_enquiries_status"),
        CheckConstraint("pickup_at < return_at", name="ck_enquiries_time_order"),
        CheckConstraint("pickup_method IN ('customer', 'staff')", name="ck_enquiries_pickup_method"),
        CheckConstraint("return_method IN ('customer', 'staff')", name="ck_enquiries_return_method"),
        Index("ix_enquiries_status_pickup", "status", "pickup_at"),
        Index("ix_enquiries_customer_created", "customer_id", "created_at"),
    )

    reference_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False)
    car_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cars.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default=EnquiryStatus.PENDING.value, server_default=EnquiryStatus.PENDING.value)
    pickup_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    return_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pickup_location: Mapped[str] = mapped_column(String(240), nullable=False)
    return_location: Mapped[str | None] = mapped_column(String(240))
    pickup_method: Mapped[str] = mapped_column(String(16), nullable=False)
    return_method: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str | None] = mapped_column(Text)
    internal_notes: Mapped[str | None] = mapped_column(Text)
    customer: Mapped["Customer"] = relationship(back_populates="enquiries")
    car: Mapped["Car"] = relationship()
