import os
import secrets

_environment = os.getenv("APP_ENV", os.getenv("FLASK_ENV", "production"))
_is_development = _environment == "development"
_secret_key = os.getenv("SECRET_KEY") or (secrets.token_urlsafe(32) if _is_development else None)


class Config:
    APP_ENV = _environment
    SECRET_KEY = _secret_key
    _database_url = os.getenv("DATABASE_URL", "postgresql+psycopg://nclass:local-password@localhost:5432/nclass_journeys")
    SQLALCHEMY_DATABASE_URI = (
        _database_url.replace("postgres://", "postgresql+psycopg://", 1)
        .replace("postgresql://", "postgresql+psycopg://", 1)
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or SECRET_KEY
    JWT_ACCESS_TOKEN_EXPIRES = int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "30")) * 60
    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_COOKIE_SECURE = os.getenv("JWT_COOKIE_SECURE", "false" if _is_development else "true").lower() == "true"
    JWT_COOKIE_SAMESITE = os.getenv("JWT_COOKIE_SAMESITE", "Lax" if _is_development else "None")
    JWT_ACCESS_COOKIE_PATH = "/api/"
    JWT_COOKIE_DOMAIN = os.getenv("JWT_COOKIE_DOMAIN") or None
    FRONTEND_ORIGINS = [
        origin.strip()
        for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://localhost:5174,http://127.0.0.1:5173,http://127.0.0.1:5174").split(",")
        if origin.strip()
    ]
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local" if _is_development else "r2")
    LOCAL_MEDIA_DIR = os.getenv("LOCAL_MEDIA_DIR", "backend/.local_uploads")
