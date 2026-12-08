import os
from urllib.parse import urlparse

import click
from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, select, text
from werkzeug.security import generate_password_hash

from backend.extensions import db
from backend.models import Car, StaffProfile, User
from backend.models.enums import StaffRole, VehicleStatus


INITIAL_VEHICLES = (
    ("mahindra-scorpio-n", "Mahindra Scorpio N", "Mahindra", "Scorpio N"),
    ("mahindra-scorpio-classic-s11", "Mahindra Scorpio Classic S11", "Mahindra", "Scorpio Classic S11"),
    ("hyundai-verna", "Hyundai Verna", "Hyundai", "Verna"),
    ("maruti-suzuki-swift", "Maruti Suzuki Swift", "Maruti Suzuki", "Swift"),
    ("maruti-suzuki-fronx", "Maruti Suzuki Fronx", "Maruti Suzuki", "Fronx"),
    ("mahindra-thar", "Mahindra Thar", "Mahindra", "Thar"),
)


def register_commands(app):
    @app.cli.command("production-readiness")
    def production_readiness():
        """Check deployment settings without displaying secret values."""
        origin_values = [origin.strip() for origin in os.getenv("FRONTEND_ORIGINS", "").split(",") if origin.strip()]
        checks = {
            "APP_ENV=production": os.getenv("APP_ENV") == "production",
            "PostgreSQL DATABASE_URL": app.config["SQLALCHEMY_DATABASE_URI"].startswith(("postgresql://", "postgresql+psycopg://")),
            "SECRET_KEY length": len(os.getenv("SECRET_KEY", "")) >= 32,
            "separate JWT_SECRET_KEY": len(os.getenv("JWT_SECRET_KEY", "")) >= 32 and os.getenv("JWT_SECRET_KEY") != os.getenv("SECRET_KEY"),
            "secure cookies": os.getenv("JWT_COOKIE_SECURE", "true").lower() == "true",
            "cross-site cookie mode": os.getenv("JWT_COOKIE_SAMESITE", "None").lower() == "none",
            "HTTPS frontend origin": bool(origin_values) and all(urlparse(origin).scheme == "https" and urlparse(origin).netloc and "*" not in urlparse(origin).netloc for origin in origin_values),
            "shared rate-limit storage": os.getenv("RATELIMIT_STORAGE_URI", "").startswith(("redis://", "rediss://")),
            "R2 storage selected": os.getenv("STORAGE_BACKEND") == "r2",
            "R2 credentials configured": all(os.getenv(key) for key in ("R2_ACCOUNT_ID", "R2_BUCKET", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")) and urlparse(os.getenv("R2_ENDPOINT_URL", "")).scheme == "https",
        }
        try:
            db.session.execute(text("SELECT 1"))
            checks["database connectivity"] = True
        except Exception:
            db.session.rollback()
            checks["database connectivity"] = False
        try:
            owner_count = db.session.scalar(select(func.count()).select_from(User).join(StaffProfile).where(User.is_active.is_(True), StaffProfile.role == StaffRole.OWNER.value)) or 0
            checks["active owner account"] = owner_count > 0
            checks["staff schema available"] = True
        except Exception:
            db.session.rollback()
            checks["active owner account"] = False
            checks["staff schema available"] = False
        for label, passed in checks.items():
            click.echo(f"{'PASS' if passed else 'FAIL'} {label}")
        if not all(checks.values()):
            raise click.ClickException("Production configuration is incomplete. Review failed checks above; secret values were not displayed.")

    @app.cli.command("seed-initial-vehicles")
    def seed_initial_vehicles():
        """Create the six supplied fleet records without adding unsupplied details."""
        added = 0
        for slug, name, brand, model in INITIAL_VEHICLES:
            existing = db.session.scalar(select(Car).where(Car.slug == slug))
            if existing:
                continue
            db.session.add(Car(
                slug=slug,
                name=name,
                brand=brand,
                model=model,
                rental_price_per_day=None,
                specifications={},
                status=VehicleStatus.AVAILABLE.value,
            ))
            added += 1
        db.session.commit()
        click.echo(f"Added {added} vehicle record(s). Existing records were left unchanged.")

    @app.cli.command("create-staff")
    @click.option("--email", prompt=True)
    @click.option("--name", prompt="Full name")
    @click.option("--role", type=click.Choice([role.value for role in StaffRole]), prompt=True)
    @click.password_option(confirmation_prompt=True)
    def create_staff(email, name, role, password):
        """Provision staff locally; there is no public staff registration route."""
        try:
            normalized_email = validate_email(email.strip(), check_deliverability=False).normalized.lower()
        except EmailNotValidError as error:
            raise click.ClickException("Enter a valid staff email address.") from error
        if len(password) < 12:
            raise click.ClickException("Staff passwords must contain at least 12 characters.")
        if not name.strip() or len(name.strip()) > 160:
            raise click.ClickException("Full name must contain 1 to 160 characters.")
        existing = db.session.scalar(select(User).where(User.email == normalized_email))
        if existing:
            raise click.ClickException("A staff account already exists for that email.")

        user = User(email=normalized_email, password_hash=generate_password_hash(password, method="scrypt"))
        db.session.add(user)
        db.session.flush()
        db.session.add(StaffProfile(user_id=user.id, full_name=name.strip(), role=role))
        db.session.commit()
        click.echo(f"Created {role} staff account for {normalized_email}.")
