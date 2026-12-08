from flask import request

from backend.api import api_bp
from backend.api.errors import APIError
from backend.services.vehicle_catalog import get_public_car, get_public_cars


def _positive_int(name, default, maximum=None):
    raw = request.args.get(name, default)
    try:
        value = int(raw)
    except (TypeError, ValueError) as error:
        raise APIError("invalid_query", f"{name} must be a positive integer.") from error
    if value < 1 or (maximum is not None and value > maximum):
        upper = f" and no greater than {maximum}" if maximum else ""
        raise APIError("invalid_query", f"{name} must be a positive integer{upper}.")
    return value


@api_bp.get("/cars")
def list_cars():
    page = _positive_int("page", 1)
    per_page = _positive_int("per_page", 12, maximum=48)
    search = request.args.get("q", "").strip()[:100]
    response = get_public_cars(page=page, per_page=per_page, search=search or None)
    return response, 200, {"Cache-Control": "public, max-age=60"}


@api_bp.get("/cars/<string:slug>")
def car_detail(slug):
    return get_public_car(slug), 200, {"Cache-Control": "public, max-age=60"}
