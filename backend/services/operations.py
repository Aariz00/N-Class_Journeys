import re
import secrets
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from uuid import UUID

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.orm import joinedload, selectinload

from backend.api.errors import APIError
from backend.extensions import db
from backend.models import ActivityLog, Car, Customer, Enquiry, PickupRecord, Rental, ReturnRecord
from backend.models.enums import EnquiryStatus, RentalStatus, ServiceMethod, StaffRole, VehicleStatus


def _required_text(value, field, maximum=240):
    if not isinstance(value, str) or not value.strip():
        raise APIError("validation_error", f"{field} is required.", details={field: "required"})
    value = value.strip()
    if len(value) > maximum:
        raise APIError("validation_error", f"{field} is too long.", details={field: f"maximum length is {maximum}"})
    return value


def _optional_text(value, field, maximum=2000):
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise APIError("validation_error", f"{field} must be text.", details={field: "invalid_type"})
    value = value.strip()
    if len(value) > maximum:
        raise APIError("validation_error", f"{field} is too long.", details={field: f"maximum length is {maximum}"})
    return value or None


def _money(value, field, *, optional=True):
    if value is None or value == "":
        if optional:
            return None
        raise APIError("validation_error", f"{field} is required.", details={field: "required"})
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, TypeError) as error:
        raise APIError("validation_error", f"{field} must be a valid monetary amount.", details={field: "invalid_amount"}) from error
    if not amount.is_finite() or amount < 0 or amount > Decimal("99999999.99"):
        raise APIError("validation_error", f"{field} must be between 0 and 99,999,999.99.", details={field: "out_of_range"})
    return amount


def _instant(value, field, *, required=True):
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise APIError("validation_error", f"{field} must be an ISO 8601 date-time with a timezone.", details={field: "invalid_format"})
    try:
        instant = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as error:
        raise APIError("validation_error", f"{field} must be an ISO 8601 date-time.", details={field: "invalid_format"}) from error
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise APIError("validation_error", f"{field} must include a timezone offset.", details={field: "timezone_required"})
    return instant.astimezone(timezone.utc)


def _utc_datetime(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _record_activity(actor_id, action, entity_type, entity_id):
    db.session.add(ActivityLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=str(entity_id)))


def serialize_admin_car(car):
    return {
        "id": str(car.id), "slug": car.slug, "name": car.name, "brand": car.brand, "model": car.model,
        "registration_number": car.registration_number, "category": car.category, "description": car.description,
        "rental_price_per_day": str(car.rental_price_per_day) if car.rental_price_per_day is not None else None,
        "specifications": car.specifications or {}, "main_image_url": car.main_image_url,
        "status": car.status, "is_featured": car.is_featured,
        "images": [{"id": str(item.id), "image_url": item.image_url, "alt_text": item.alt_text, "position": item.position, "is_primary": item.is_primary, "object_key": item.object_key} for item in car.images],
        "created_at": car.created_at.isoformat(), "updated_at": car.updated_at.isoformat(),
    }


def _slug_for(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:170]
    if not slug:
        raise APIError("validation_error", "Vehicle name must contain letters or numbers.", details={"name": "invalid"})
    return slug


def create_vehicle(payload, actor_id):
    if not isinstance(payload, dict):
        raise APIError("invalid_json", "A JSON object is required.")
    brand = _required_text(payload.get("brand"), "brand", 100)
    model = _required_text(payload.get("model"), "model", 120)
    name = _required_text(payload.get("name", f"{brand} {model}"), "name", 180)
    slug = _slug_for(name)
    if db.session.scalar(select(Car.id).where(Car.slug == slug)):
        slug = f"{slug}-{secrets.token_hex(3)}"
    specs = payload.get("specifications")
    if specs is not None and not isinstance(specs, dict):
        raise APIError("validation_error", "specifications must be an object.", details={"specifications": "invalid_type"})
    status = payload.get("status", VehicleStatus.INACTIVE.value)
    allowed_statuses = {item.value for item in VehicleStatus}
    if not isinstance(status, str) or status not in allowed_statuses:
        raise APIError("validation_error", "status is invalid.", details={"status": "invalid_choice"})
    is_featured = payload.get("is_featured", False)
    if not isinstance(is_featured, bool):
        raise APIError("validation_error", "is_featured must be a boolean.", details={"is_featured": "invalid_type"})

    registration_number = _optional_text(payload.get("registration_number"), "registration_number", 32)
    if registration_number and db.session.scalar(select(Car.id).where(Car.registration_number == registration_number)):
        raise APIError("registration_number_in_use", "That registration number is already assigned to a vehicle.", 409)
    if status == VehicleStatus.RENTED.value:
        raise APIError("invalid_vehicle_status", "A vehicle becomes rented when its pickup is recorded.", 409)
    car = Car(
        slug=slug, name=name, brand=brand, model=model,
        registration_number=registration_number,
        category=_optional_text(payload.get("category"), "category", 80),
        description=_optional_text(payload.get("description"), "description", 5000),
        rental_price_per_day=_money(payload.get("rental_price_per_day"), "rental_price_per_day"),
        specifications=specs or {},
        main_image_url=_optional_text(payload.get("main_image_url"), "main_image_url", 2000),
        status=status, is_featured=is_featured,
    )
    db.session.add(car)
    db.session.flush()
    _record_activity(actor_id, "vehicle_created", "car", car.id)
    db.session.commit()
    return {"data": serialize_admin_car(car)}


def get_admin_vehicles(page=1, per_page=25, search=None, status=None):
    query = select(Car)
    if status:
        query = query.where(Car.status == status)
    if search:
        pattern = f"%{search}%"
        query = query.where(or_(Car.name.ilike(pattern), Car.brand.ilike(pattern), Car.model.ilike(pattern), Car.registration_number.ilike(pattern)))
    total = db.session.scalar(select(func.count()).select_from(query.subquery())) or 0
    cars = db.session.scalars(query.options(joinedload(Car.images)).order_by(Car.created_at.desc()).offset((page - 1) * per_page).limit(per_page)).unique().all()
    return {"data": [serialize_admin_car(car) for car in cars], "meta": {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page}}


def update_vehicle(car_id, payload, actor_id):
    if not isinstance(payload, dict):
        raise APIError("invalid_json", "A JSON object is required.")
    car = db.session.scalar(select(Car).where(Car.id == car_id).with_for_update())
    if car is None:
        raise APIError("vehicle_not_found", "Vehicle not found.", 404)
    fields = {"name": 180, "brand": 100, "model": 120, "registration_number": 32, "category": 80, "description": 5000, "main_image_url": 2000}
    registration_value = payload.get("registration_number") if "registration_number" in payload else None
    if registration_value not in (None, ""):
        registration_value = _optional_text(registration_value, "registration_number", 32)
        duplicate = db.session.scalar(select(Car.id).where(Car.registration_number == registration_value, Car.id != car.id))
        if duplicate:
            raise APIError("registration_number_in_use", "That registration number is already assigned to a vehicle.", 409)
    for field, maximum in fields.items():
        if field in payload:
            if field == "registration_number":
                setattr(car, field, registration_value)
                continue
            setattr(car, field, _optional_text(payload[field], field, maximum) if field in {"registration_number", "category", "description", "main_image_url"} else _required_text(payload[field], field, maximum))
    if "rental_price_per_day" in payload:
        car.rental_price_per_day = _money(payload["rental_price_per_day"], "rental_price_per_day")
    if "specifications" in payload:
        if not isinstance(payload["specifications"], dict):
            raise APIError("validation_error", "specifications must be an object.", details={"specifications": "invalid_type"})
        car.specifications = payload["specifications"]
    if "status" in payload:
        if not isinstance(payload["status"], str) or payload["status"] not in {item.value for item in VehicleStatus}:
            raise APIError("validation_error", "status is invalid.", details={"status": "invalid_choice"})
        if payload["status"] == VehicleStatus.RENTED.value:
            raise APIError("invalid_vehicle_status", "A vehicle becomes rented when its pickup is recorded.", 409)
        if payload["status"] == VehicleStatus.AVAILABLE.value:
            active_rental = db.session.scalar(select(Rental.id).where(Rental.car_id == car.id, Rental.status == RentalStatus.ACTIVE.value).limit(1))
            if active_rental:
                raise APIError("vehicle_has_active_rental", "An active rental must be returned before making the vehicle available.", 409)
        car.status = payload["status"]
    if "is_featured" in payload:
        if not isinstance(payload["is_featured"], bool):
            raise APIError("validation_error", "is_featured must be a boolean.", details={"is_featured": "invalid_type"})
        car.is_featured = payload["is_featured"]
    _record_activity(actor_id, "vehicle_updated", "car", car.id)
    db.session.commit()
    return {"data": serialize_admin_car(car)}


def _serialize_admin_enquiry(enquiry):
    return {"id": str(enquiry.id), "customer": {"full_name": enquiry.customer.full_name, "phone": enquiry.customer.normalized_phone, "email": enquiry.customer.email}, "vehicle": {"slug": enquiry.car.slug, "name": enquiry.car.name}, "status": enquiry.status, "pickup_at": enquiry.pickup_at.isoformat(), "return_at": enquiry.return_at.isoformat(), "pickup_location": enquiry.pickup_location, "return_location": enquiry.return_location, "pickup_method": enquiry.pickup_method, "return_method": enquiry.return_method, "message": enquiry.message, "internal_notes": enquiry.internal_notes, "created_at": enquiry.created_at.isoformat()}


def list_enquiries(page=1, per_page=25, search=None, status=None):
    query = select(Enquiry).join(Customer).join(Car)
    if status:
        query = query.where(Enquiry.status == status)
    if search:
        pattern = f"%{search}%"
        query = query.where(or_(Customer.full_name.ilike(pattern), Customer.normalized_phone.ilike(pattern), Car.name.ilike(pattern)))
    total = db.session.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.session.scalars(query.options(joinedload(Enquiry.customer), joinedload(Enquiry.car)).order_by(Enquiry.created_at.desc()).offset((page - 1) * per_page).limit(per_page)).unique().all()
    return {"data": [_serialize_admin_enquiry(item) for item in items], "meta": {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page}}


def _rental_reference():
    return "NCJR-" + secrets.token_hex(6).upper()


def update_enquiry(enquiry_id, payload, actor_id):
    if not isinstance(payload, dict):
        raise APIError("invalid_json", "A JSON object is required.")
    with db.session.begin():
        enquiry = db.session.scalar(select(Enquiry).options(joinedload(Enquiry.customer), joinedload(Enquiry.car)).where(Enquiry.id == enquiry_id).with_for_update())
        if enquiry is None:
            raise APIError("enquiry_not_found", "Enquiry not found.", 404)
        if "internal_notes" in payload:
            enquiry.internal_notes = _optional_text(payload["internal_notes"], "internal_notes", 4000)
        requested_status = payload.get("status")
        if requested_status is not None:
            allowed = {item.value for item in EnquiryStatus}
            if not isinstance(requested_status, str) or requested_status not in allowed:
                raise APIError("validation_error", "Enquiry status is invalid.", details={"status": "invalid_choice"})
            if requested_status == EnquiryStatus.CONFIRMED.value:
                if enquiry.status != EnquiryStatus.APPROVED.value:
                    raise APIError("invalid_transition", "Approve the enquiry before confirming it.", 409)
                car = db.session.scalar(select(Car).where(Car.id == enquiry.car_id).with_for_update())
                if car.status not in (VehicleStatus.AVAILABLE.value, VehicleStatus.RENTED.value):
                    raise APIError("vehicle_unavailable", "This vehicle cannot be confirmed in its current status.", 409)
                if car.rental_price_per_day is None:
                    raise APIError("price_not_configured", "Set this vehicle's rental price before confirming the booking.", 409)
                overlap = db.session.scalar(select(Rental.id).where(
                    Rental.car_id == car.id,
                    Rental.status.in_((RentalStatus.CONFIRMED.value, RentalStatus.ACTIVE.value)),
                    Rental.scheduled_pickup_at < enquiry.return_at,
                    Rental.scheduled_return_at > enquiry.pickup_at,
                ).limit(1))
                if overlap:
                    raise APIError("vehicle_date_conflict", "This vehicle already has a confirmed or active rental during those dates.", 409)
                rental = Rental(
                    rental_reference=_rental_reference(), customer_id=enquiry.customer_id, car_id=car.id, enquiry_id=enquiry.id, created_by_id=actor_id,
                    customer_name_snapshot=enquiry.customer.full_name, customer_phone_snapshot=enquiry.customer.normalized_phone,
                    vehicle_name_snapshot=car.name, vehicle_brand_snapshot=car.brand, vehicle_model_snapshot=car.model,
                    registration_number_snapshot=car.registration_number,
                    status=RentalStatus.CONFIRMED.value, scheduled_pickup_at=enquiry.pickup_at, scheduled_return_at=enquiry.return_at,
                    pickup_location=enquiry.pickup_location, return_location=enquiry.return_location,
                    pickup_method=enquiry.pickup_method, return_method=enquiry.return_method,
                    rental_price_per_day=car.rental_price_per_day,
                )
                db.session.add(rental)
                enquiry.status = requested_status
                _record_activity(actor_id, "rental_confirmed", "rental", rental.rental_reference)
            else:
                transitions = {
                    EnquiryStatus.UNDER_REVIEW.value: {EnquiryStatus.PENDING.value},
                    EnquiryStatus.APPROVED.value: {EnquiryStatus.PENDING.value, EnquiryStatus.UNDER_REVIEW.value},
                    EnquiryStatus.REJECTED.value: {EnquiryStatus.PENDING.value, EnquiryStatus.UNDER_REVIEW.value, EnquiryStatus.APPROVED.value},
                    EnquiryStatus.CANCELLED.value: {EnquiryStatus.PENDING.value, EnquiryStatus.UNDER_REVIEW.value, EnquiryStatus.APPROVED.value, EnquiryStatus.CONFIRMED.value},
                    EnquiryStatus.PENDING.value: set(),
                }
                if enquiry.status not in transitions.get(requested_status, set()):
                    raise APIError("invalid_transition", "That enquiry status transition is not allowed.", 409)
                if requested_status == EnquiryStatus.CANCELLED.value and enquiry.status == EnquiryStatus.CONFIRMED.value:
                    rental = db.session.scalar(select(Rental).where(Rental.enquiry_id == enquiry.id).with_for_update())
                    if rental and rental.status == RentalStatus.ACTIVE.value:
                        raise APIError("invalid_transition", "An active rental must be completed through the return workflow.", 409)
                    if rental:
                        rental.status = RentalStatus.CANCELLED.value
                enquiry.status = requested_status
            _record_activity(actor_id, "enquiry_status_changed", "enquiry", enquiry.id)
        elif "internal_notes" in payload:
            _record_activity(actor_id, "enquiry_notes_updated", "enquiry", enquiry.id)
    return {"data": _serialize_admin_enquiry(enquiry)}


def _customer_summary(customer):
    return {"id": str(customer.id), "full_name": customer.full_name, "phone": customer.normalized_phone, "email": customer.email, "total_enquiries": len(customer.enquiries), "total_rentals": len(customer.rentals), "created_at": customer.created_at.isoformat()}


def list_customers(page=1, per_page=25, search=None):
    query = select(Customer)
    if search:
        pattern = f"%{search}%"
        query = query.where(or_(Customer.full_name.ilike(pattern), Customer.normalized_phone.ilike(pattern), Customer.email.ilike(pattern)))
    total = db.session.scalar(select(func.count()).select_from(query.subquery())) or 0
    customers = db.session.scalars(query.options(selectinload(Customer.enquiries), selectinload(Customer.rentals)).order_by(Customer.created_at.desc()).offset((page - 1) * per_page).limit(per_page)).unique().all()
    return {"data": [_customer_summary(customer) for customer in customers], "meta": {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page}}


def get_customer(customer_id):
    customer = db.session.execute(select(Customer).options(selectinload(Customer.enquiries).joinedload(Enquiry.car), selectinload(Customer.rentals).joinedload(Rental.car)).where(Customer.id == customer_id)).unique().scalar_one_or_none()
    if customer is None:
        raise APIError("customer_not_found", "Customer not found.", 404)
    result = _customer_summary(customer)
    result["internal_notes"] = customer.internal_notes
    result["enquiries"] = [{"status": item.status, "vehicle_name": item.car.name, "pickup_at": item.pickup_at.isoformat(), "return_at": item.return_at.isoformat(), "created_at": item.created_at.isoformat()} for item in sorted(customer.enquiries, key=lambda row: row.created_at, reverse=True)]
    result["rentals"] = [{"reference": item.rental_reference, "status": item.status, "vehicle_name": item.vehicle_name_snapshot, "pickup_at": item.scheduled_pickup_at.isoformat(), "return_at": item.scheduled_return_at.isoformat(), "agreed_rental_amount": str(item.agreed_rental_amount) if item.agreed_rental_amount is not None else None} for item in sorted(customer.rentals, key=lambda row: row.created_at, reverse=True)]
    return {"data": result}


def update_customer(customer_id, payload, actor_id):
    if not isinstance(payload, dict):
        raise APIError("invalid_json", "A JSON object is required.")
    customer = db.session.get(Customer, customer_id)
    if customer is None:
        raise APIError("customer_not_found", "Customer not found.", 404)
    if "full_name" in payload:
        customer.full_name = _required_text(payload["full_name"], "full_name", 160)
    if "email" in payload:
        email = _optional_text(payload["email"], "email", 254)
        if email:
            try:
                email = validate_email(email, check_deliverability=False).normalized
            except EmailNotValidError as error:
                raise APIError("validation_error", "email must be a valid email address.", details={"email": "invalid"}) from error
        customer.email = email
    if "internal_notes" in payload:
        customer.internal_notes = _optional_text(payload["internal_notes"], "internal_notes", 4000)
    _record_activity(actor_id, "customer_updated", "customer", customer.id)
    db.session.commit()
    return get_customer(customer.id)


def serialize_rental(rental):
    from backend.models import StaffProfile, User
    def staff_name(record):
        if record is None: return None
        return db.session.scalar(select(StaffProfile.full_name).join(User, User.id == StaffProfile.user_id).where(User.id == record.handled_by_id))
    return {"id": str(rental.id), "reference": rental.rental_reference, "customer": {"id": str(rental.customer_id), "name": rental.customer_name_snapshot, "phone": rental.customer_phone_snapshot}, "vehicle": {"id": str(rental.car_id), "name": rental.vehicle_name_snapshot, "brand": rental.vehicle_brand_snapshot, "model": rental.vehicle_model_snapshot, "registration_number": rental.registration_number_snapshot}, "status": rental.status, "scheduled_pickup_at": rental.scheduled_pickup_at.isoformat(), "scheduled_return_at": rental.scheduled_return_at.isoformat(), "pickup_location": rental.pickup_location, "return_location": rental.return_location, "pickup_method": rental.pickup_method, "return_method": rental.return_method, "rental_price_per_day": str(rental.rental_price_per_day), "agreed_rental_amount": str(rental.agreed_rental_amount) if rental.agreed_rental_amount is not None else None, "security_amount": str(rental.security_amount) if rental.security_amount is not None else None, "pickup_staff": staff_name(rental.pickup_record), "return_staff": staff_name(rental.return_record), "created_at": rental.created_at.isoformat()}


def list_rentals(page=1, per_page=25, status=None, car_slug=None, search=None, date_from=None, date_to=None):
    query = select(Rental).join(Car).join(Customer)
    if status:
        query = query.where(Rental.status == status)
    if car_slug:
        query = query.where(Car.slug == car_slug)
    if search:
        pattern = f"%{search}%"
        query = query.where(or_(Rental.rental_reference.ilike(pattern), Rental.customer_name_snapshot.ilike(pattern), Rental.customer_phone_snapshot.ilike(pattern), Rental.vehicle_name_snapshot.ilike(pattern)))
    if date_from:
        query = query.where(Rental.scheduled_pickup_at >= date_from)
    if date_to:
        query = query.where(Rental.scheduled_return_at < date_to)
    total = db.session.scalar(select(func.count()).select_from(query.subquery())) or 0
    rentals = db.session.scalars(query.order_by(Rental.scheduled_pickup_at.desc()).offset((page - 1) * per_page).limit(per_page)).all()
    return {"data": [serialize_rental(item) for item in rentals], "meta": {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page}}


def record_pickup(rental_id, payload, actor_id):
    if not isinstance(payload, dict):
        raise APIError("invalid_json", "A JSON object is required.")
    actual_at = _instant(payload.get("actual_pickup_at"), "actual_pickup_at")
    location = _required_text(payload.get("pickup_location"), "pickup_location", 240)
    method = payload.get("pickup_method")
    if not isinstance(method, str) or method not in {item.value for item in ServiceMethod}:
        raise APIError("validation_error", "pickup_method is invalid.", details={"pickup_method": "invalid_choice"})
    odometer = payload.get("odometer_reading")
    if odometer is not None and (not isinstance(odometer, int) or odometer < 0):
        raise APIError("validation_error", "odometer_reading must be a nonnegative integer.", details={"odometer_reading": "invalid"})
    with db.session.begin():
        rental = db.session.scalar(select(Rental).where(Rental.id == rental_id).with_for_update())
        if rental is None:
            raise APIError("rental_not_found", "Rental not found.", 404)
        if rental.status != RentalStatus.CONFIRMED.value:
            raise APIError("invalid_transition", "Only a confirmed rental can be handed over.", 409)
        car = db.session.scalar(select(Car).where(Car.id == rental.car_id).with_for_update())
        if car.status not in (VehicleStatus.AVAILABLE.value, VehicleStatus.RENTED.value):
            raise APIError("vehicle_unavailable", "This vehicle cannot be handed over in its current status.", 409)
        conflict = db.session.scalar(select(Rental.id).where(
            Rental.car_id == car.id, Rental.id != rental.id,
            Rental.status.in_((RentalStatus.CONFIRMED.value, RentalStatus.ACTIVE.value)),
            Rental.scheduled_pickup_at < rental.scheduled_return_at,
            Rental.scheduled_return_at > rental.scheduled_pickup_at,
        ).limit(1))
        if conflict:
            raise APIError("vehicle_date_conflict", "Another confirmed or active rental overlaps this handover.", 409)
        pickup = PickupRecord(rental_id=rental.id, handled_by_id=actor_id, actual_pickup_at=actual_at, pickup_location=location, pickup_method=method,
            vehicle_condition=_optional_text(payload.get("vehicle_condition"), "vehicle_condition", 4000), odometer_reading=odometer,
            fuel_level=_optional_text(payload.get("fuel_level"), "fuel_level", 32), internal_notes=_optional_text(payload.get("internal_notes"), "internal_notes", 4000))
        rental.status = RentalStatus.ACTIVE.value
        car.status = VehicleStatus.RENTED.value
        db.session.add(pickup)
        _record_activity(actor_id, "vehicle_handed_over", "rental", rental.id)
        db.session.flush()
    return {"data": serialize_rental(rental)}


def record_return(rental_id, payload, actor_id):
    if not isinstance(payload, dict):
        raise APIError("invalid_json", "A JSON object is required.")
    actual_at = _instant(payload.get("actual_return_at"), "actual_return_at")
    location = _required_text(payload.get("return_location"), "return_location", 240)
    method = payload.get("return_method")
    if not isinstance(method, str) or method not in {item.value for item in ServiceMethod}:
        raise APIError("validation_error", "return_method is invalid.", details={"return_method": "invalid_choice"})
    odometer = payload.get("odometer_reading")
    if odometer is not None and (not isinstance(odometer, int) or odometer < 0):
        raise APIError("validation_error", "odometer_reading must be a nonnegative integer.", details={"odometer_reading": "invalid"})
    with db.session.begin():
        rental = db.session.scalar(select(Rental).where(Rental.id == rental_id).with_for_update())
        if rental is None:
            raise APIError("rental_not_found", "Rental not found.", 404)
        if rental.status != RentalStatus.ACTIVE.value:
            raise APIError("invalid_transition", "Only an active rental can be returned.", 409)
        pickup = db.session.scalar(select(PickupRecord).where(PickupRecord.rental_id == rental.id))
        if pickup and actual_at < _utc_datetime(pickup.actual_pickup_at):
            raise APIError("validation_error", "Return must occur after the recorded handover.", 400)
        if pickup and pickup.odometer_reading is not None and odometer is not None and odometer < pickup.odometer_reading:
            raise APIError("validation_error", "Return odometer cannot be lower than pickup odometer.", 400)
        car = db.session.scalar(select(Car).where(Car.id == rental.car_id).with_for_update())
        returned = ReturnRecord(rental_id=rental.id, handled_by_id=actor_id, actual_return_at=actual_at, return_location=location, return_method=method,
            vehicle_condition=_optional_text(payload.get("vehicle_condition"), "vehicle_condition", 4000), odometer_reading=odometer,
            fuel_level=_optional_text(payload.get("fuel_level"), "fuel_level", 32), damage_notes=_optional_text(payload.get("damage_notes"), "damage_notes", 4000),
            internal_notes=_optional_text(payload.get("internal_notes"), "internal_notes", 4000))
        rental.status = RentalStatus.COMPLETED.value
        if car.status not in (VehicleStatus.MAINTENANCE.value, VehicleStatus.INACTIVE.value):
            car.status = VehicleStatus.AVAILABLE.value
        db.session.add(returned)
        _record_activity(actor_id, "vehicle_returned", "rental", rental.id)
        db.session.flush()
    return {"data": serialize_rental(rental)}
