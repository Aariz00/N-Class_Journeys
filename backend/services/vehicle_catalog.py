from sqlalchemy import func, or_, select

from backend.api.errors import APIError
from backend.extensions import db
from backend.models import Car
from backend.models.enums import VehicleStatus


PUBLIC_STATUSES = (VehicleStatus.AVAILABLE.value, VehicleStatus.RENTED.value)


def serialize_public_car(car):
    primary_image = next((image for image in car.images if image.is_primary), None)
    latest_uploaded_image = max(car.images, key=lambda image: image.position, default=None)
    cover_image_url = (primary_image.image_url if primary_image else None) or (latest_uploaded_image.image_url if latest_uploaded_image else None) or car.main_image_url
    images = [image.image_url for image in car.images if image.image_url]
    if car.main_image_url and car.main_image_url not in images:
        images.insert(0, car.main_image_url)

    return {
        "slug": car.slug,
        "name": car.name,
        "brand": car.brand,
        "model": car.model,
        "category": car.category,
        "description": car.description,
        "rental_price_per_day": str(car.rental_price_per_day) if car.rental_price_per_day is not None else None,
        "currency": "INR",
        "specifications": car.specifications or {},
        "main_image_url": car.main_image_url,
        "cover_image_url": cover_image_url,
        "images": images,
        "is_featured": car.is_featured,
        "availability_label": None,
    }


def get_public_cars(page=1, per_page=12, search=None):
    query = select(Car).where(Car.status.in_(PUBLIC_STATUSES))
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(or_(Car.name.ilike(pattern), Car.brand.ilike(pattern), Car.model.ilike(pattern), Car.category.ilike(pattern)))

    total = db.session.scalar(select(func.count()).select_from(query.subquery())) or 0
    cars = db.session.scalars(
        query.order_by(Car.is_featured.desc(), Car.brand.asc(), Car.model.asc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    ).all()
    return {
        "data": [serialize_public_car(car) for car in cars],
        "meta": {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page},
    }


def get_public_car(slug):
    car = db.session.scalar(select(Car).where(Car.slug == slug, Car.status.in_(PUBLIC_STATUSES)))
    if car is None:
        raise APIError("vehicle_not_found", "Vehicle not found.", 404)
    return {"data": serialize_public_car(car)}
