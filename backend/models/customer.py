from sqlalchemy import Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.extensions import db
from backend.models.mixins import Timestamped, UUIDPrimaryKey


class Customer(UUIDPrimaryKey, Timestamped, db.Model):
    __tablename__ = "customers"
    __table_args__ = (Index("ix_customers_name", "full_name"),)

    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    normalized_phone: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    email: Mapped[str | None] = mapped_column(String(254))
    internal_notes: Mapped[str | None] = mapped_column(Text)
    enquiries: Mapped[list["Enquiry"]] = relationship(back_populates="customer")
    rentals: Mapped[list["Rental"]] = relationship(back_populates="customer")
