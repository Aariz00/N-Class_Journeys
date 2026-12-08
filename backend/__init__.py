from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import text
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from backend.api import api_bp
from backend.api.errors import register_error_handlers
from backend.commands import register_commands
from backend.config import Config
from backend.extensions import db, jwt, limiter, migrate
from backend.models import ActivityLog, Car, CarImage, Customer, Enquiry, PickupRecord, Rental, ReturnRecord, StaffProfile, User


def create_app(config_object=Config):
    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.config.from_object(config_object)
    app.config["MAX_CONTENT_LENGTH"] = app.config.get("MAX_CONTENT_LENGTH") or 8 * 1024 * 1024
    if not app.config.get("SECRET_KEY") or not app.config.get("JWT_SECRET_KEY"):
        raise RuntimeError("SECRET_KEY and JWT_SECRET_KEY must be configured outside local development.")

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["FRONTEND_ORIGINS"]}}, supports_credentials=True)
    register_error_handlers(app)
    app.register_blueprint(api_bp)
    register_commands(app)

    @app.after_request
    def prevent_private_enquiry_caching(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if app.config.get("APP_ENV") == "production":
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        if request.path.startswith("/api/operations/media/"):
            response.headers["Cache-Control"] = "private, no-store"
        elif request.path.startswith(("/api/enquiries", "/api/auth", "/api/admin", "/api/operations", "/api/dashboard")):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/health/ready")
    def readiness():
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ready", "database": "connected"})

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": {"code": "not_found", "message": "Resource not found."}}), 404

    @app.errorhandler(500)
    def internal_error(_error):
        app.logger.exception("Unhandled application error")
        return jsonify({"error": {"code": "internal_error", "message": "An unexpected error occurred."}}), 500

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify({"error": {"code": error.name.lower().replace(" ", "_"), "message": error.description}}), error.code

    return app
