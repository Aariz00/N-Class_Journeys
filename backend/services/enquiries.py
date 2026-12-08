import hashlib
import re
import secrets
from datetime import datetime, timezone

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from backend.api.errors import APIError
from backend.extensions import db
from backend.models import Car, Customer, Enquiry
from backend.models.enums import ServiceMethod, VehicleStatus


def _text(payload, field, *, required=False, max_length=240):
    value = payload.get(field)
    if value is None:
        if required:
            raise APIError("validation_error", f"{field} is required.", details={field: "required"})
        return None
    if not isinstance(value, str):
        raise APIError("validation_error", f"{field} must be text.", details={field: "invalid_type"})
    value = value.strip()
    if required and not value:
        raise APIError("validation_error", f"{field} is required.", details={field: "required"})
    if len(value) > max_length:
        raise APIError("validation_error", f"{field} is too long.", details={field: f"maximum length is {max_length}"})
    return value or None


def _phone(value):
    if not isinstance(value, str):
        raise APIError("validation_error", "phone must be a valid phone number.", details={"phone": "invalid"})
    cleaned = re.sub(r"[\s().-]", "", value)
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if cleaned.startswith("+"):
        digits = cleaned[1:]
        if not digits.isdigit() or not 8 <= len(digits) <= 15:
            raise APIError("validation_error", "phone must be a valid international number.", details={"phone": "invalid"})
        return "+" + digits
    digits = re.sub(r"\D", "", cleaned)
    if digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    if len(digits) == 10:
        return "+91" + digits
    raise APIError("validation_error", "phone must be a valid phone number.", details={"phone": "invalid"})


def _datetime(payload, field):
    value = payload.get(field)
    if not isinstance(value, str) or not value.strip():
        raise APIError("validation_error", f"{field} is required.", details={field: "required"})
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as error:
        raise APIError("validation_error", f"{field} must be an ISO 8601 date-time.", details={field: "invalid_format"}) from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise APIError("validation_error", f"{field} must include a timezone offset.", details={field: "timezone_required"})
    return parsed.astimezone(timezone.utc)


def _method(payload, field):
    value = payload.get(field)
    allowed = {method.value for method in ServiceMethod}
    if not isinstance(value, str) or value not in allowed:
        raise APIError("validation_error", f"{field} must be 'customer' or 'staff'.", details={field: "invalid_choice"})
    return value


def _validated_payload(payload):
    if not isinstance(payload, dict):
        raise APIError("invalid_json", "A JSON object is required.")

    name = _text(payload, "full_name", required=True, max_length=160)
    phone = _phone(payload.get("phone"))
    email = _text(payload, "email", max_length=254)
    if email:
        try:
            email = validate_email(email, check_deliverability=False).normalized
        except EmailNotValidError as error:
            raise APIError("validation_error", "email must be a valid email address.", details={"email": "invalid"}) from error

    car_slug = _text(payload, "car_slug", required=True, max_length=180)
    pickup_at = _datetime(payload, "pickup_at")
    return_at = _datetime(payload, "return_at")
    now = datetime.now(timezone.utc)
    if pickup_at <= now:
        raise APIError("validation_error", "pickup_at must be in the future.", details={"pickup_at": "must be in the future"})
    if return_at <= pickup_at:
        raise APIError("validation_error", "return_at must be after pickup_at.", details={"return_at": "must be after pickup_at"})

    return {
        "full_name": name,
        "phone": phone,
        "email": email,
        "car_slug": car_slug,
        "pickup_at": pickup_at,
        "return_at": return_at,
        "pickup_location": _text(payload, "pickup_location", required=True, max_length=240),
        "return_location": _text(payload, "return_location", max_length=240),
        "pickup_method": _method(payload, "pickup_method"),
        "return_method": _method(payload, "return_method"),
        "message": _text(payload, "message", max_length=2000),
    }


def create_public_enquiry(payload):
    fields = _validated_payload(payload)
    reference = "NCJ-" + secrets.token_urlsafe(24)
    reference_hash = hashlib.sha256(reference.encode("utf-8")).hexdigest()

    with db.session.begin():
        car = db.session.scalar(select(Car).where(
            Car.slug == fields["car_slug"],
            Car.status.in_((VehicleStatus.AVAILABLE.value, VehicleStatus.RENTED.value)),
        ))
        if car is None:
            raise APIError("vehicle_not_found", "Vehicle not found or not accepting enquiries.", 404)

        dialect_name = db.session.get_bind().dialect.name
        if dialect_name == "postgresql":
            insert_customer = postgres_insert
        elif dialect_name == "sqlite":
            insert_customer = sqlite_insert
        else:
            raise APIError("unsupported_database", "Customer deduplication is supported on PostgreSQL and SQLite.", 503)
        upsert = insert_customer(Customer).values(
            full_name=fields["full_name"],
            normalized_phone=fields["phone"],
            email=fields["email"],
        ).on_conflict_do_update(
            index_elements=[Customer.normalized_phone],
            set_={"normalized_phone": Customer.normalized_phone},
        ).returning(Customer.id)
        customer_id = db.session.execute(upsert).scalar_one()
        enquiry = Enquiry(
            reference_hash=reference_hash,
            customer_id=customer_id,
            car_id=car.id,
            pickup_at=fields["pickup_at"],
            return_at=fields["return_at"],
            pickup_location=fields["pickup_location"],
            return_location=fields["return_location"],
            pickup_method=fields["pickup_method"],
            return_method=fields["return_method"],
            message=fields["message"],
        )
        db.session.add(enquiry)
        db.session.flush()
        result = {
            "reference": reference,
            "status": enquiry.status,
            "car_name": car.name,
            "pickup_at": enquiry.pickup_at.isoformat(),
            "return_at": enquiry.return_at.isoformat(),
        }

    return {"data": result}


def get_public_enquiry_status(reference):
    reference_hash = hashlib.sha256(reference.encode("utf-8")).hexdigest()
    enquiry = db.session.scalar(select(Enquiry).where(Enquiry.reference_hash == reference_hash))
    if enquiry is None:
        raise APIError("enquiry_not_found", "No enquiry was found for that reference.", 404)
    return {"data": {
        "reference": reference,
        "status": enquiry.status,
        "car_name": enquiry.car.name,
        "pickup_at": enquiry.pickup_at.isoformat(),
        "return_at": enquiry.return_at.isoformat(),
    }}
