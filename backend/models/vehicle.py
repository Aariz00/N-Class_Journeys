import uuid
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.extensions import db
from backend.models.enums import VehicleStatus
from backend.models.mixins import Timestamped, UUIDPrimaryKey


class Car(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "cars"
    __table_args__ = (
        CheckConstraint("status IN ('available', 'rented', 'maintenance', 'inactive')", name="ck_cars_status"),
        CheckConstraint("rental_price_per_day IS NULL OR rental_price_per_day >= 0", name="ck_cars_daily_price_nonnegative"),
        Index("ix_cars_public_status_name", "status", "brand", "model"),
    )

    slug: Mapped[str] = mapped_column(String(180), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    registration_number: Mapped[str | None] = mapped_column(String(32), unique=True)
    category: Mapped[str | None] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(Text)
    rental_price_per_day: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    specifications: Mapped[dict | None] = mapped_column(JSON)
    main_image_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default=VehicleStatus.AVAILABLE.value, server_default=VehicleStatus.AVAILABLE.value)
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    images: Mapped[list["CarImage"]] = relationship(back_populates="car", cascade="all, delete-orphan", order_by="CarImage.position")


class CarImage(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "car_images"
    __table_args__ = (Index("ix_car_images_car_position", "car_id", "position"),)

    car_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cars.id", ondelete="CASCADE"), nullable=False)
    object_key: Mapped[str | None] = mapped_column(String(512), unique=True)
    image_url: Mapped[str | None] = mapped_column(Text)
    alt_text: Mapped[str | None] = mapped_column(String(240))
    position: Mapped[int] = mapped_column(nullable=False, default=0, server_default="0")
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    car: Mapped[Car] = relationship(back_populates="images")
