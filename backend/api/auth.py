from datetime import datetime, timezone
from uuid import UUID

from flask import jsonify, request
from flask_jwt_extended import create_access_token, get_csrf_token, get_jwt, get_jwt_identity, jwt_required, set_access_cookies, unset_jwt_cookies
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from werkzeug.security import check_password_hash
from email_validator import EmailNotValidError, validate_email

from backend.api import api_bp
from backend.api.errors import APIError
from backend.auth.permissions import _staff_from_token
from backend.extensions import db, jwt, limiter
from backend.models import ActivityLog, TokenBlocklist, User


def _record_activity(user_id, action):
    db.session.add(ActivityLog(
        actor_id=user_id,
        action=action,
        entity_type="staff_user",
        entity_id=str(user_id),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:512] if request.user_agent else None,
    ))


@jwt.token_in_blocklist_loader
def token_is_revoked(_header, payload):
    return db.session.scalar(select(TokenBlocklist.id).where(TokenBlocklist.jti == payload["jti"])) is not None


@jwt.unauthorized_loader
def missing_token(_reason):
    return jsonify({"error": {"code": "authentication_required", "message": "Please sign in to continue."}}), 401


@jwt.expired_token_loader
def expired_token(_header, _payload):
    return jsonify({"error": {"code": "session_expired", "message": "Your session has expired. Please sign in again."}}), 401


@jwt.invalid_token_loader
def invalid_token(_reason):
    return jsonify({"error": {"code": "invalid_session", "message": "Your session is invalid. Please sign in again."}}), 401


@jwt.token_verification_failed_loader
def verification_failed(_header, _payload):
    return jsonify({"error": {"code": "invalid_session", "message": "Your session is invalid. Please sign in again."}}), 401


@jwt.revoked_token_loader
def revoked_token(_header, _payload):
    return jsonify({"error": {"code": "session_revoked", "message": "Your session has ended. Please sign in again."}}), 401


@api_bp.post("/auth/login")
@limiter.limit("5 per minute")
def login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise APIError("invalid_json", "A JSON object is required.")
    email = payload.get("email")
    password = payload.get("password")
    if not isinstance(email, str) or not isinstance(password, str) or len(password) > 256:
        raise APIError("credentials_invalid", "Email or password is incorrect.", 401)
    try:
        normalized_email = validate_email(email.strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        raise APIError("credentials_invalid", "Email or password is incorrect.", 401) from None

    user = db.session.scalar(select(User).options(joinedload(User.profile)).where(User.email == normalized_email))
    if user is None or not user.is_active or not user.profile or not check_password_hash(user.password_hash, password):
        raise APIError("credentials_invalid", "Email or password is incorrect.", 401)

    token = create_access_token(identity=str(user.id))
    _record_activity(user.id, "staff_login")
    db.session.commit()
    response = jsonify({"data": {"user": {"id": str(user.id), "name": user.profile.full_name, "email": user.email, "role": user.profile.role}, "csrf_token": get_csrf_token(token)}})
    set_access_cookies(response, token)
    response.headers["Cache-Control"] = "no-store"
    return response


@api_bp.get("/auth/me")
@jwt_required()
def current_staff():
    user = _staff_from_token()
    if user is None or user.profile is None:
        return jsonify({"error": {"code": "staff_access_required", "message": "Staff access is required."}}), 403
    response = jsonify({"data": {"user": {"id": str(user.id), "name": user.profile.full_name, "email": user.email, "role": user.profile.role}, "csrf_token": get_jwt()["csrf"]}})
    response.headers["Cache-Control"] = "no-store"
    return response


@api_bp.post("/auth/logout")
@jwt_required()
def logout():
    token = get_jwt()
    user_id = UUID(get_jwt_identity())
    db.session.add(TokenBlocklist(jti=token["jti"], user_id=user_id, expires_at=datetime.fromtimestamp(token["exp"], timezone.utc)))
    _record_activity(user_id, "staff_logout")
    db.session.commit()
    response = jsonify({"data": {"logged_out": True}})
    unset_jwt_cookies(response)
    response.headers["Cache-Control"] = "no-store"
    return response
