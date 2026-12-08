from flask import Blueprint

api_bp = Blueprint("api", __name__, url_prefix="/api")

from backend.api import admin, auth, cars, dashboard, enquiries  # noqa: E402,F401
