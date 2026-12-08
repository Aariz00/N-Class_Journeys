from flask import g, jsonify, request
from datetime import datetime, timedelta, timezone
import uuid
from sqlalchemy import select

from backend.api import api_bp
from backend.api.errors import APIError
from backend.auth.permissions import roles_required
from backend.models.enums import EnquiryStatus, RentalStatus, StaffRole, VehicleStatus
from backend.services.operations import (
    create_vehicle, get_admin_vehicles, get_customer, list_customers, list_enquiries,
    list_rentals, record_pickup, record_return, update_customer, update_enquiry, update_vehicle,
)


def _pagination():
    try:
        page = int(request.args.get("page", "1"))
        per_page = int(request.args.get("per_page", "25"))
    except ValueError as error:
        raise APIError("invalid_query", "page and per_page must be positive integers.") from error
    if page < 1 or not 1 <= per_page <= 100:
        raise APIError("invalid_query", "page must be positive and per_page must be between 1 and 100.")
    return page, per_page


def _date_boundary(value, *, next_day=False):
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))
    except (TypeError, ValueError) as error:
        raise APIError("invalid_query", "Dates must use YYYY-MM-DD format.") from error
    if next_day: parsed += timedelta(days=1)
    return parsed.astimezone(timezone.utc)


def _uuid_filter(name):
    value = request.args.get(name)
    if not value: return None
    try: return uuid.UUID(value)
    except (TypeError, ValueError) as error: raise APIError("invalid_query", f"{name} must be a valid UUID.") from error


@api_bp.get("/admin/cars")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_list_cars():
    page, per_page = _pagination()
    status = request.args.get("status")
    if status and status not in {item.value for item in VehicleStatus}:
        raise APIError("invalid_query", "Vehicle status is invalid.")
    return get_admin_vehicles(page, per_page, request.args.get("q", "").strip()[:100] or None, status), 200, {"Cache-Control": "no-store"}


@api_bp.post("/admin/cars")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_create_car():
    result = create_vehicle(request.get_json(silent=True), g.current_staff.id)
    return result, 201, {"Cache-Control": "no-store"}


@api_bp.patch("/admin/cars/<uuid:car_id>")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_update_car(car_id):
    return update_vehicle(car_id, request.get_json(silent=True), g.current_staff.id), 200, {"Cache-Control": "no-store"}


@api_bp.get("/admin/enquiries")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_list_enquiries():
    page, per_page = _pagination()
    status = request.args.get("status")
    if status and status not in {item.value for item in EnquiryStatus}:
        raise APIError("invalid_query", "Enquiry status is invalid.")
    return list_enquiries(page, per_page, request.args.get("q", "").strip()[:100] or None, status), 200, {"Cache-Control": "no-store"}


@api_bp.patch("/admin/enquiries/<uuid:enquiry_id>")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_update_enquiry(enquiry_id):
    return update_enquiry(enquiry_id, request.get_json(silent=True), g.current_staff.id), 200, {"Cache-Control": "no-store"}


@api_bp.get("/admin/customers")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_list_customers():
    page, per_page = _pagination()
    return list_customers(page, per_page, request.args.get("q", "").strip()[:100] or None), 200, {"Cache-Control": "no-store"}


@api_bp.get("/admin/customers/<uuid:customer_id>")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_customer_detail(customer_id):
    return get_customer(customer_id), 200, {"Cache-Control": "no-store"}


@api_bp.patch("/admin/customers/<uuid:customer_id>")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_update_customer(customer_id):
    return update_customer(customer_id, request.get_json(silent=True), g.current_staff.id), 200, {"Cache-Control": "no-store"}


@api_bp.get("/admin/staff")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_list_staff():
    from sqlalchemy import select
    from backend.extensions import db
    from backend.models import StaffProfile, User
    rows = db.session.execute(select(User.id, User.is_active, StaffProfile.full_name, StaffProfile.role).join(StaffProfile, StaffProfile.user_id == User.id).order_by(StaffProfile.full_name)).all()
    return jsonify({"data": [{"id": str(user_id), "is_active": active, "name": name, "role": role} for user_id, active, name, role in rows]}), 200, {"Cache-Control": "no-store"}


@api_bp.patch("/admin/staff/<uuid:user_id>")
@roles_required(StaffRole.OWNER.value)
def admin_update_staff(user_id):
    from sqlalchemy import func, select
    from backend.extensions import db
    from backend.models import ActivityLog, StaffProfile, User
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict): raise APIError("invalid_json", "A JSON object is required.")
    user = db.session.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None: raise APIError("staff_not_found", "Staff member not found.", 404)
    profile = db.session.scalar(select(StaffProfile).where(StaffProfile.user_id == user.id).with_for_update())
    if profile is None: raise APIError("staff_not_found", "Staff profile not found.", 404)
    if user.id == g.current_staff.id: raise APIError("self_update_not_allowed", "Use the owner account to change another staff member.", 409)
    new_role = payload.get("role", profile.role)
    new_active = payload.get("is_active", user.is_active)
    if "role" in payload:
        if not isinstance(payload["role"], str) or payload["role"] not in {role.value for role in StaffRole}:
            raise APIError("validation_error", "Staff role is invalid.", details={"role": "invalid_choice"})
    if "is_active" in payload:
        if not isinstance(payload["is_active"], bool): raise APIError("validation_error", "is_active must be a boolean.", details={"is_active": "invalid_type"})
    if (profile.role == StaffRole.OWNER.value and user.is_active) and (new_role != StaffRole.OWNER.value or not new_active):
        db.session.scalars(select(User).join(StaffProfile).where(User.is_active.is_(True), StaffProfile.role == StaffRole.OWNER.value).with_for_update()).all()
        owners = db.session.scalar(select(func.count()).select_from(User).join(StaffProfile).where(User.is_active.is_(True), StaffProfile.role == StaffRole.OWNER.value)) or 0
        if owners <= 1: raise APIError("last_owner_required", "At least one active owner account must remain.", 409)
    profile.role = new_role
    user.is_active = new_active
    db.session.add(ActivityLog(actor_id=g.current_staff.id, action="staff_access_updated", entity_type="staff", entity_id=str(user.id), details={"role": profile.role, "is_active": user.is_active}))
    db.session.commit()
    return {"data": {"id": str(user.id), "name": profile.full_name, "role": profile.role, "is_active": user.is_active}}, 200, {"Cache-Control": "no-store"}


@api_bp.get("/admin/rentals")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_list_rentals():
    page, per_page = _pagination()
    status = request.args.get("status")
    if status and status not in {item.value for item in RentalStatus}:
        raise APIError("invalid_query", "Rental status is invalid.")
    date_from = _date_boundary(request.args["date_from"]) if request.args.get("date_from") else None
    date_to = _date_boundary(request.args["date_to"], next_day=True) if request.args.get("date_to") else None
    return list_rentals(page, per_page, status, request.args.get("car_slug"), request.args.get("q", "").strip()[:100] or None, date_from, date_to), 200, {"Cache-Control": "no-store"}


@api_bp.get("/operations/queue")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value, StaffRole.OPERATIONS.value)
def operations_queue():
    from datetime import datetime, timezone
    from sqlalchemy import select
    from backend.extensions import db
    from backend.models import Rental
    now = datetime.now(timezone.utc)
    pickups = db.session.scalars(select(Rental).where(Rental.status == RentalStatus.CONFIRMED.value).order_by(Rental.scheduled_pickup_at).limit(20)).all()
    returns = db.session.scalars(select(Rental).where(Rental.status == RentalStatus.ACTIVE.value).order_by(Rental.scheduled_return_at).limit(20)).all()
    def item(rental, event):
        return {"rental_id": str(rental.id), "reference": rental.rental_reference, "event": event, "customer_name": rental.customer_name_snapshot, "customer_phone": rental.customer_phone_snapshot, "vehicle_name": rental.vehicle_name_snapshot, "status": rental.status, "scheduled_at": (rental.scheduled_pickup_at if event == "pickup" else rental.scheduled_return_at).isoformat(), "location": rental.pickup_location if event == "pickup" else rental.return_location, "method": rental.pickup_method if event == "pickup" else rental.return_method}
    response = jsonify({"data": {"pickups": [item(rental, "pickup") for rental in pickups], "returns": [item(rental, "return") for rental in returns]}})
    response.headers["Cache-Control"] = "no-store"
    return response


@api_bp.post("/operations/rentals/<uuid:rental_id>/pickup")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value, StaffRole.OPERATIONS.value)
def operations_record_pickup(rental_id):
    return record_pickup(rental_id, request.get_json(silent=True), g.current_staff.id), 200, {"Cache-Control": "no-store"}


@api_bp.post("/operations/rentals/<uuid:rental_id>/return")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value, StaffRole.OPERATIONS.value)
def operations_record_return(rental_id):
    return record_return(rental_id, request.get_json(silent=True), g.current_staff.id), 200, {"Cache-Control": "no-store"}


@api_bp.get("/reports/summary")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def reports_summary():
    from sqlalchemy import func, or_, select
    from backend.extensions import db
    from backend.models import ActivityLog, Car, Rental, StaffProfile, User

    start = _date_boundary(request.args["date_from"]) if request.args.get("date_from") else None
    end = _date_boundary(request.args["date_to"], next_day=True) if request.args.get("date_to") else None
    base = select(Rental)
    if start: base = base.where(Rental.scheduled_pickup_at >= start)
    if end: base = base.where(Rental.scheduled_return_at <= end)
    status_filter = request.args.get("status")
    if status_filter and status_filter not in {item.value for item in RentalStatus}: raise APIError("invalid_query", "Rental status is invalid.")
    if status_filter: base = base.where(Rental.status == status_filter)
    if request.args.get("car_slug"): base = base.join(Car).where(Car.slug == request.args["car_slug"])
    customer_id = _uuid_filter("customer_id")
    staff_id = _uuid_filter("staff_id")
    if customer_id: base = base.where(Rental.customer_id == customer_id)
    if staff_id:
        from backend.models import PickupRecord, ReturnRecord
        base = base.where(or_(select(PickupRecord.id).where(PickupRecord.rental_id == Rental.id, PickupRecord.handled_by_id == staff_id).exists(), select(ReturnRecord.id).where(ReturnRecord.rental_id == Rental.id, ReturnRecord.handled_by_id == staff_id).exists()))
    if request.args.get("q"):
        pattern = f"%{request.args['q'].strip()[:100]}%"
        base = base.where(or_(Rental.customer_name_snapshot.ilike(pattern), Rental.customer_phone_snapshot.ilike(pattern), Rental.rental_reference.ilike(pattern), Rental.vehicle_name_snapshot.ilike(pattern)))
    total = db.session.scalar(select(func.count()).select_from(base.subquery())) or 0
    counts = {status: db.session.scalar(select(func.count()).select_from(base.where(Rental.status == status).subquery())) or 0 for status in (RentalStatus.CONFIRMED.value, RentalStatus.ACTIVE.value, RentalStatus.COMPLETED.value, RentalStatus.CANCELLED.value)}
    rentals = db.session.scalars(base.order_by(Rental.scheduled_pickup_at.desc()).limit(500)).all()
    staff_names = {str(user_id): name for user_id, name in db.session.execute(select(StaffProfile.user_id, StaffProfile.full_name)).all()}
    filtered_rentals = base.subquery()
    car_rows = db.session.execute(select(filtered_rentals.c.vehicle_name_snapshot, func.count()).group_by(filtered_rentals.c.vehicle_name_snapshot).order_by(filtered_rentals.c.vehicle_name_snapshot)).all()
    activity_query = select(StaffProfile.full_name, ActivityLog.action, func.count(ActivityLog.id)).join(User, User.id == StaffProfile.user_id).join(ActivityLog, ActivityLog.actor_id == User.id).where(ActivityLog.action.in_(("vehicle_handed_over", "vehicle_returned")))
    if start: activity_query = activity_query.where(ActivityLog.created_at >= start)
    if end: activity_query = activity_query.where(ActivityLog.created_at < end)
    if staff_id: activity_query = activity_query.where(User.id == staff_id)
    activity_rows = db.session.execute(activity_query.group_by(StaffProfile.full_name, ActivityLog.action).order_by(StaffProfile.full_name)).all()
    return jsonify({"data": {"total_rentals": total, **{f"{key}_rentals": value for key, value in counts.items()}, "vehicle_history": [{"vehicle": name, "rental_count": count} for name, count in car_rows], "staff_activity": [{"staff": name, "action": action, "count": count} for name, action, count in activity_rows], "rental_rows": [{"reference": r.rental_reference, "customer": r.customer_name_snapshot, "vehicle": r.vehicle_name_snapshot, "status": r.status, "pickup_at": r.scheduled_pickup_at.isoformat(), "return_at": r.scheduled_return_at.isoformat(), "daily_price": str(r.rental_price_per_day), "agreed_amount": str(r.agreed_rental_amount) if r.agreed_rental_amount is not None else "", "pickup_staff": staff_names.get(str(r.pickup_record.handled_by_id), "") if r.pickup_record else "", "return_staff": staff_names.get(str(r.return_record.handled_by_id), "") if r.return_record else ""} for r in rentals]}}), 200, {"Cache-Control": "no-store"}


@api_bp.get("/reports/rentals.csv")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def reports_rentals_csv():
    import csv
    import io
    from flask import Response
    from sqlalchemy import select
    from backend.extensions import db
    from backend.models import Rental
    query = select(Rental).order_by(Rental.scheduled_pickup_at.desc())
    status = request.args.get("status")
    if status:
        if status not in {item.value for item in RentalStatus}: raise APIError("invalid_query", "Rental status is invalid.")
        query = query.where(Rental.status == status)
    if request.args.get("date_from"): query = query.where(Rental.scheduled_pickup_at >= _date_boundary(request.args["date_from"]))
    if request.args.get("date_to"): query = query.where(Rental.scheduled_return_at < _date_boundary(request.args["date_to"], next_day=True))
    if request.args.get("car_slug"):
        from backend.models import Car
        query = query.join(Car).where(Car.slug == request.args["car_slug"])
    customer_id = _uuid_filter("customer_id")
    staff_id = _uuid_filter("staff_id")
    if customer_id: query = query.where(Rental.customer_id == customer_id)
    if staff_id:
        from sqlalchemy import or_
        from backend.models import PickupRecord, ReturnRecord
        query = query.where(or_(select(PickupRecord.id).where(PickupRecord.rental_id == Rental.id, PickupRecord.handled_by_id == staff_id).exists(), select(ReturnRecord.id).where(ReturnRecord.rental_id == Rental.id, ReturnRecord.handled_by_id == staff_id).exists()))
    if request.args.get("q"):
        from sqlalchemy import or_
        pattern = f"%{request.args['q'].strip()[:100]}%"
        query = query.where(or_(Rental.customer_name_snapshot.ilike(pattern), Rental.customer_phone_snapshot.ilike(pattern), Rental.rental_reference.ilike(pattern), Rental.vehicle_name_snapshot.ilike(pattern)))
    rows = db.session.scalars(query.limit(10000)).all()
    from backend.models import StaffProfile
    staff_names = {str(user_id): name for user_id, name in db.session.execute(select(StaffProfile.user_id, StaffProfile.full_name)).all()}
    def safe_cell(value):
        value = str(value or "")
        return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Rental reference", "Customer", "Vehicle", "Status", "Pickup (UTC)", "Return (UTC)", "Daily price", "Agreed amount", "Pickup staff", "Return staff"])
    for rental in rows:
        writer.writerow([safe_cell(value) for value in [rental.rental_reference, rental.customer_name_snapshot, rental.vehicle_name_snapshot, rental.status, rental.scheduled_pickup_at.isoformat(), rental.scheduled_return_at.isoformat(), rental.rental_price_per_day, rental.agreed_rental_amount, staff_names.get(str(rental.pickup_record.handled_by_id), "") if rental.pickup_record else "", staff_names.get(str(rental.return_record.handled_by_id), "") if rental.return_record else ""]])
    return Response("\ufeff" + output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=nclass-rental-report.csv", "Cache-Control": "no-store"})


@api_bp.post("/admin/cars/<uuid:car_id>/images")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value)
def admin_upload_car_image(car_id):
    from backend.extensions import db
    from backend.models import Car, CarImage
    from backend.services.storage import put_image
    car = db.session.get(Car, car_id)
    if car is None: raise APIError("vehicle_not_found", "Vehicle not found.", 404)
    upload = request.files.get("file")
    if upload is None: raise APIError("invalid_upload", "Select an image file.")
    content_type = upload.mimetype
    key = put_image(upload.read(), content_type, "vehicles")
    image_url = f"{request.url_root.rstrip('/')}/api/media/public/{key}"
    for existing_image in car.images:
        existing_image.is_primary = False
    image = CarImage(car_id=car.id, object_key=key, image_url=image_url, alt_text=car.name, position=len(car.images), is_primary=True)
    car.main_image_url = image.image_url
    db.session.add(image); db.session.commit()
    return {"data": {"id": str(image.id), "image_url": image.image_url, "is_primary": image.is_primary}}, 201, {"Cache-Control": "no-store"}


@api_bp.post("/operations/rentals/<uuid:rental_id>/photos")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value, StaffRole.OPERATIONS.value)
def operations_upload_rental_photo(rental_id):
    from backend.extensions import db
    from backend.models import PickupRecord, Rental, ReturnRecord
    from backend.services.storage import put_image
    record_type = request.form.get("record_type")
    if record_type not in {"pickup", "return"}: raise APIError("invalid_record_type", "record_type must be pickup or return.")
    rental = db.session.get(Rental, rental_id)
    if rental is None: raise APIError("rental_not_found", "Rental not found.", 404)
    model = PickupRecord if record_type == "pickup" else ReturnRecord
    record = db.session.scalar(select(model).where(model.rental_id == rental.id))
    if record is None: raise APIError("record_not_found", "Save the handover or return record before attaching photos.", 409)
    upload = request.files.get("file")
    if upload is None: raise APIError("invalid_upload", "Select an image file.")
    photos = list(record.photos or [])
    if len(photos) >= 10: raise APIError("upload_limit", "A handover or return can have at most 10 photos.", 409)
    key = put_image(upload.read(), upload.mimetype, f"rentals/{rental.id.hex}")
    photos.append(key); record.photos = photos; db.session.commit()
    return {"data": {"object_key": key}}, 201, {"Cache-Control": "no-store"}


@api_bp.get("/media/public/<path:object_key>")
def public_vehicle_media(object_key):
    from flask import Response
    from backend.extensions import db
    from backend.models import CarImage
    from backend.services.storage import read_public
    if not db.session.scalar(select(CarImage.id).where(CarImage.object_key == object_key)):
        raise APIError("media_not_found", "Image not found.", 404)
    data = read_public(object_key)
    extension = object_key.rsplit(".", 1)[-1]
    return Response(data, mimetype={"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}[extension], headers={"Cache-Control": "public, max-age=3600", "X-Content-Type-Options": "nosniff"})


@api_bp.get("/operations/media/<path:object_key>")
@roles_required(StaffRole.OWNER.value, StaffRole.ADMIN.value, StaffRole.OPERATIONS.value)
def private_rental_media(object_key):
    from flask import Response
    from backend.extensions import db
    from backend.models import PickupRecord, ReturnRecord
    from backend.services.storage import read_private
    if db.engine.dialect.name == "postgresql":
        from sqlalchemy import cast
        from sqlalchemy.dialects.postgresql import JSONB
        found = any(db.session.scalar(select(model.id).where(cast(model.photos, JSONB).contains([object_key]))) for model in (PickupRecord, ReturnRecord))
    else:
        found = any(object_key in (photos or []) for model in (PickupRecord, ReturnRecord) for photos in db.session.scalars(select(model.photos)).all())
    if not found: raise APIError("media_not_found", "Attachment not found.", 404)
    data = read_private(object_key)
    extension = object_key.rsplit(".", 1)[-1]
    return Response(data, mimetype={"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}[extension], headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})
