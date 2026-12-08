from enum import StrEnum


class VehicleStatus(StrEnum):
    AVAILABLE = "available"
    RENTED = "rented"
    MAINTENANCE = "maintenance"
    INACTIVE = "inactive"


class EnquiryStatus(StrEnum):
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class RentalStatus(StrEnum):
    CONFIRMED = "confirmed"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class StaffRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin_staff"
    OPERATIONS = "operations_staff"


class ServiceMethod(StrEnum):
    SELF = "customer"
    STAFF = "staff"
