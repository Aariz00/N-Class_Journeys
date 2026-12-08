import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.extensions import db
from backend.models.enums import RentalStatus
from backend.models.mixins import Timestamped, UUIDPrimaryKey


class Rental(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "rentals"
    __table_args__ = (
        CheckConstraint("status IN ('confirmed', 'active', 'completed', 'cancelled')", name="ck_rentals_status"),
        CheckConstraint("scheduled_pickup_at < scheduled_return_at", name="ck_rentals_time_order"),
        CheckConstraint("pickup_method IN ('customer', 'staff')", name="ck_rentals_pickup_method"),
        CheckConstraint("return_method IN ('customer', 'staff')", name="ck_rentals_return_method"),
        CheckConstraint("rental_price_per_day >= 0", name="ck_rentals_daily_price_nonnegative"),
        CheckConstraint("agreed_rental_amount IS NULL OR agreed_rental_amount >= 0", name="ck_rentals_agreed_amount_nonnegative"),
        CheckConstraint("security_amount IS NULL OR security_amount >= 0", name="ck_rentals_security_amount_nonnegative"),
        Index("ix_rentals_car_status_dates", "car_id", "status", "scheduled_pickup_at", "scheduled_return_at"),
        Index("ix_rentals_status_dates", "status", "scheduled_pickup_at", "scheduled_return_at"),
    )

    rental_reference: Mapped[str] = mapped_column(String(24), nullable=False, unique=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False)
    car_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cars.id", ondelete="RESTRICT"), nullable=False)
    enquiry_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("enquiries.id", ondelete="SET NULL"), unique=True)
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    customer_name_snapshot: Mapped[str] = mapped_column(String(160), nullable=False)
    customer_phone_snapshot: Mapped[str] = mapped_column(String(16), nullable=False)
    vehicle_name_snapshot: Mapped[str] = mapped_column(String(180), nullable=False)
    vehicle_brand_snapshot: Mapped[str] = mapped_column(String(100), nullable=False)
    vehicle_model_snapshot: Mapped[str] = mapped_column(String(120), nullable=False)
    registration_number_snapshot: Mapped[str | None] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default=RentalStatus.CONFIRMED.value, server_default=RentalStatus.CONFIRMED.value)
    scheduled_pickup_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scheduled_return_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pickup_location: Mapped[str] = mapped_column(String(240), nullable=False)
    return_location: Mapped[str | None] = mapped_column(String(240))
    pickup_method: Mapped[str] = mapped_column(String(16), nullable=False)
    return_method: Mapped[str] = mapped_column(String(16), nullable=False)
    rental_price_per_day: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    agreed_rental_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    security_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    internal_notes: Mapped[str | None] = mapped_column(Text)
    customer: Mapped["Customer"] = relationship(back_populates="rentals")
    car: Mapped["Car"] = relationship()
    pickup_record: Mapped["PickupRecord"] = relationship(back_populates="rental", uselist=False)
    return_record: Mapped["ReturnRecord"] = relationship(back_populates="rental", uselist=False)


class PickupRecord(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "pickup_records"
    __table_args__ = (CheckConstraint("odometer_reading IS NULL OR odometer_reading >= 0", name="ck_pickup_odometer_nonnegative"), CheckConstraint("pickup_method IN ('customer', 'staff')", name="ck_pickup_records_method"))

    rental_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("rentals.id", ondelete="RESTRICT"), nullable=False, unique=True)
    handled_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    actual_pickup_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pickup_location: Mapped[str] = mapped_column(String(240), nullable=False)
    pickup_method: Mapped[str] = mapped_column(String(16), nullable=False)
    vehicle_condition: Mapped[str | None] = mapped_column(Text)
    odometer_reading: Mapped[int | None] = mapped_column()
    fuel_level: Mapped[str | None] = mapped_column(String(32))
    photos: Mapped[list | None] = mapped_column(db.JSON)
    internal_notes: Mapped[str | None] = mapped_column(Text)
    rental: Mapped[Rental] = relationship(back_populates="pickup_record")


class ReturnRecord(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "return_records"
    __table_args__ = (CheckConstraint("odometer_reading IS NULL OR odometer_reading >= 0", name="ck_return_odometer_nonnegative"), CheckConstraint("return_method IN ('customer', 'staff')", name="ck_return_records_method"))

    rental_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("rentals.id", ondelete="RESTRICT"), nullable=False, unique=True)
    handled_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    actual_return_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    return_location: Mapped[str] = mapped_column(String(240), nullable=False)
    return_method: Mapped[str] = mapped_column(String(16), nullable=False)
    vehicle_condition: Mapped[str | None] = mapped_column(Text)
    odometer_reading: Mapped[int | None] = mapped_column()
    fuel_level: Mapped[str | None] = mapped_column(String(32))
    photos: Mapped[list | None] = mapped_column(db.JSON)
    damage_notes: Mapped[str | None] = mapped_column(Text)
    internal_notes: Mapped[str | None] = mapped_column(Text)
    rental: Mapped[Rental] = relationship(back_populates="return_record")
