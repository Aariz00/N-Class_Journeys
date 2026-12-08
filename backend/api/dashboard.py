from datetime import datetime, timezone

from flask import g, jsonify
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from backend.api import api_bp
from backend.auth.permissions import roles_required
from backend.extensions import db
from backend.models import ActivityLog, Car, Enquiry, Rental, StaffProfile
from backend.models.enums import EnquiryStatus, RentalStatus, StaffRole, VehicleStatus


def _count(model, *conditions):
    return db.session.scalar(select(func.count()).select_from(model).where(*conditions)) or 0


def _enquiry_item(enquiry):
    return {
        "customer_name": enquiry.customer.full_name,
        "vehicle_name": enquiry.car.name,
        "status": enquiry.status,
        "created_at": enquiry.created_at.isoformat(),
        "pickup_at": enquiry.pickup_at.isoformat(),
        "return_at": enquiry.return_at.isoformat(),
    }


def _rental_item(rental):
    return {
        "reference": rental.rental_reference,
        "customer_name": rental.customer_name_snapshot,
        "vehicle_name": rental.vehicle_name_snapshot,
        "status": rental.status,
        "scheduled_pickup_at": rental.scheduled_pickup_at.isoformat(),
        "scheduled_return_at": rental.scheduled_return_at.isoformat(),
    }


@api_bp.get("/dashboard/summary")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def dashboard_summary():
    now = datetime.now(timezone.utc)
    metrics = {
        "total_vehicles": _count(Car),
        "available_vehicles": _count(Car, Car.status == VehicleStatus.AVAILABLE.value),
        "rented_vehicles": _count(Car, Car.status == VehicleStatus.RENTED.value),
        "maintenance_vehicles": _count(Car, Car.status == VehicleStatus.MAINTENANCE.value),
        "pending_enquiries": _count(Enquiry, Enquiry.status == EnquiryStatus.PENDING.value),
        "confirmed_rentals": _count(Rental, Rental.status == RentalStatus.CONFIRMED.value),
        "active_rentals": _count(Rental, Rental.status == RentalStatus.ACTIVE.value),
        "completed_rentals": _count(Rental, Rental.status == RentalStatus.COMPLETED.value),
    }

    recent_enquiries = db.session.scalars(
        select(Enquiry).options(joinedload(Enquiry.customer), joinedload(Enquiry.car))
        .order_by(Enquiry.created_at.desc()).limit(6)
    ).unique().all()
    upcoming_pickups = db.session.scalars(
        select(Rental).where(Rental.status == RentalStatus.CONFIRMED.value, Rental.scheduled_pickup_at >= now)
        .order_by(Rental.scheduled_pickup_at.asc()).limit(5)
    ).all()
    upcoming_returns = db.session.scalars(
        select(Rental).where(Rental.status == RentalStatus.ACTIVE.value, Rental.scheduled_return_at >= now)
        .order_by(Rental.scheduled_return_at.asc()).limit(5)
    ).all()
    recently_completed = db.session.scalars(
        select(Rental).where(Rental.status == RentalStatus.COMPLETED.value)
        .order_by(Rental.updated_at.desc()).limit(5)
    ).all()
    activity = db.session.execute(
        select(ActivityLog, StaffProfile.full_name)
        .outerjoin(StaffProfile, StaffProfile.user_id == ActivityLog.actor_id)
        .order_by(ActivityLog.created_at.desc()).limit(8)
    ).all()

    response = jsonify({"data": {
        "metrics": metrics,
        "recent_enquiries": [_enquiry_item(item) for item in recent_enquiries],
        "upcoming_pickups": [_rental_item(item) for item in upcoming_pickups],
        "upcoming_returns": [_rental_item(item) for item in upcoming_returns],
        "recently_completed": [_rental_item(item) for item in recently_completed],
        "recent_activity": [{"action": item.action, "entity_type": item.entity_type, "staff_name": staff_name, "created_at": item.created_at.isoformat()} for item, staff_name in activity],
    }})
    response.headers["Cache-Control"] = "no-store"
    return response
