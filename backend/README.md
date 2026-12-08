# Backend

Flask REST API with SQLAlchemy models, PostgreSQL configuration, Flask-Migrate, JWT foundations, rate limiting, and an application factory.

## Local setup

From the repository root, install dependencies, configure PostgreSQL, and apply the migration:

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
flask --app backend.wsgi:app db upgrade
flask --app backend.wsgi:app seed-initial-vehicles
flask --app backend.wsgi:app run
```

Run the isolated API smoke tests with `FLASK_ENV=development .venv/bin/python -m unittest discover -s backend/tests -v`. They use an in-memory SQLite database and do not write to the configured PostgreSQL database.

PostgreSQL must be running and match `DATABASE_URL` (Neon URLs using `postgresql://` or `postgres://` are normalized to psycopg 3). `seed-initial-vehicles` is idempotent and creates the six vehicle records named in the brief. It sets only the supplied brand/model/name and initial `available` status; price, category, description, photos, and specifications remain unset. Existing records are never overwritten.

## API routes

- `GET /api/health` — liveness check.
- `GET /api/health/ready` — checks database connectivity.
- `GET /api/cars?page=1&per_page=12&q=` — public vehicle catalogue; excludes maintenance and inactive vehicles. Response: `{ "data": [], "meta": { "page", "per_page", "total", "pages" } }`.
- `GET /api/cars/<slug>` — public vehicle details. Registration numbers and storage object keys are never serialized.
- `POST /api/enquiries` — validated public enquiry submission. Creates or reuses a customer by normalized phone, stores a hash of a random public reference, rate-limits requests, and returns the reference once.
- `POST /api/enquiries/status` — rate-limited lookup with `{ "reference": "…" }`, returning only reference, status, vehicle name and scheduled dates. The reference is sent in the request body and is not placed in a URL. It never returns customer details or internal notes.
- `/api/admin/*` — staff-only vehicle, enquiry, customer, rental, and staff directory endpoints. Staff role and access changes are owner-only; other records require owner/admin roles.
- `/api/operations/*` — staff-only handover/return queue and workflows. Operations staff can record handovers, returns, and protected condition photos.
- `GET /api/reports/summary` and `GET /api/reports/rentals.csv` — owner/admin reports and filtered CSV export. Filters include date range (Asia/Kolkata calendar dates), vehicle slug, customer ID, staff ID, status, and search. CSV is capped at 10,000 rows and spreadsheet formula cells are escaped.
- `POST /api/admin/cars/<id>/images` — owner/admin vehicle photo upload. `POST /api/operations/rentals/<id>/photos` attaches private photos after a pickup/return record exists. Uploads accept JPEG/PNG/WebP with content signature validation and an 8 MB per-file limit. Private media requires an authenticated operations role; public media is limited to images linked to active vehicle image records.

Enquiry date-time inputs must be ISO 8601 with a timezone offset; stored values are normalized to UTC. Ten digit local phone numbers are normalized to India `+91`; international E.164 numbers are accepted. Rate limiting uses in-memory storage locally; set `RATELIMIT_STORAGE_URI` to a shared Redis service for a multi-instance production deployment.

Staff login uses short-lived JWT access cookies with CSRF protection, `HttpOnly`, configurable `Secure` and `SameSite` behavior, database-backed revocation on logout, and role checks on protected routes. In production, keep `JWT_COOKIE_SECURE=true`, configure an exact `FRONTEND_ORIGINS` list, and use HTTPS. Provision the first owner interactively with `flask --app backend.wsgi:app create-staff --role owner`; the CLI prompts for email, name, and a password and never stores the password in plain text. No public staff registration endpoint exists.

Before accepting production traffic, run `flask --app backend.wsgi:app production-readiness`. It reports only pass/fail labels and checks the production environment, strong separate signing keys, PostgreSQL, HTTPS origins, secure cookies, shared Redis rate limiting, R2 variables, database connectivity, and an active owner. It never prints credential values. Also run `flask --app backend.wsgi:app db check` to verify that the database schema matches the migrations.

Set `STORAGE_BACKEND=local` for development; local files go to `LOCAL_MEDIA_DIR` (default `backend/.local_uploads/`, gitignored). For production set `STORAGE_BACKEND=r2`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, and `R2_ENDPOINT_URL=https://<R2_ACCOUNT_ID>.r2.cloudflarestorage.com`. The app reads/writes R2 through the S3-compatible API; it does not use the Render filesystem for production files. R2 credentials are not present in this repository and must be configured as host secrets before production upload use. Vehicle images are served from the public media route; rental condition photos are stored under private rental keys and require staff authentication on retrieval.

For a protected backup, use `pg_dump --format=custom --no-owner "$DATABASE_URL" --file nclass-backup.dump`, copy it to a separate durable location, and test restoration against a separate database with `pg_restore --no-owner --clean --if-exists --dbname "$DATABASE_URL" nclass-backup.dump`. Configure scheduled Neon backups or this job before launch; the application host filesystem is not a backup destination.

Create future schema revisions with `flask --app backend.wsgi:app db migrate -m "describe schema change"`, review the generated migration, then apply it using `flask --app backend.wsgi:app db upgrade`. Never run the development seed command against production without reviewing its effects first.
