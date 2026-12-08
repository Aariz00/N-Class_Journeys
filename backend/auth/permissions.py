from functools import wraps
from types import SimpleNamespace
from uuid import UUID

from flask import g, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from backend.extensions import db
from backend.models import User


def _staff_from_token():
    try:
        user_id = UUID(get_jwt_identity())
    except (TypeError, ValueError, AttributeError):
        return None
    return db.session.scalar(
        select(User).options(joinedload(User.profile)).where(User.id == user_id, User.is_active.is_(True))
    )


def roles_required(*roles):
    def decorate(view):
        @wraps(view)
        @jwt_required()
        def wrapped(*args, **kwargs):
            user = _staff_from_token()
            if user is None or user.profile is None:
                return jsonify({"error": {"code": "staff_access_required", "message": "Staff access is required."}}), 403
            if user.profile.role not in roles:
                return jsonify({"error": {"code": "insufficient_permissions", "message": "You do not have permission to perform this action."}}), 403
            staff_id = user.id
            db.session.commit()
            g.current_staff = SimpleNamespace(id=staff_id)
            return view(*args, **kwargs)
        return wrapped
    return decorate
