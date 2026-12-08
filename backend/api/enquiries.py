from flask import request

from backend.api import api_bp
from backend.api.errors import APIError
from backend.extensions import limiter
from backend.services.enquiries import create_public_enquiry, get_public_enquiry_status


@api_bp.post("/enquiries")
@limiter.limit("10 per minute")
def create_enquiry():
    return create_public_enquiry(request.get_json(silent=True)), 201, {"Cache-Control": "no-store"}


@api_bp.post("/enquiries/status")
@limiter.limit("10 per minute")
def enquiry_status():
    payload = request.get_json(silent=True)
    reference = payload.get("reference") if isinstance(payload, dict) else None
    if not isinstance(reference, str) or not 8 <= len(reference.strip()) <= 120:
        raise APIError("validation_error", "Enter a valid enquiry reference.", details={"reference": "invalid"})
    return get_public_enquiry_status(reference.strip()), 200, {"Cache-Control": "no-store"}
