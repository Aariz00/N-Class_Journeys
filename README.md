# N — Class Journeys

Project foundation for a self-drive rental website and operations system for Jabalpur, Madhya Pradesh. The frontend is React + Vite; the API is Flask; PostgreSQL is the persistence layer. Business information, prices, vehicle specifications, contact details, and legal terms remain configurable until supplied by the owner.

## Repository layout

- `frontend/` — React customer/admin application.
- `backend/` — Flask API application and requirements.
- `.env.example` — local/backend and deployment configuration reference.
- `frontend/.env.example` — frontend API base URL.

## Local development

1. Create a PostgreSQL database and set `DATABASE_URL` in `.env` (copy `.env.example`).
2. Install API dependencies: `python -m venv .venv && source .venv/bin/activate && pip install -r backend/requirements.txt`.
3. Start the API: `flask --app backend.wsgi:app run`.
4. In `frontend/`, run `npm install`, copy `.env.example` to `.env`, then run `npm run dev`.

The API health check is `GET http://localhost:5000/api/health`. Apply the database migration with `flask --app backend.wsgi:app db upgrade`, then run `flask --app backend.wsgi:app seed-initial-vehicles` to insert the six vehicle names supplied in the project brief. PostgreSQL must be running or `DATABASE_URL` must point to a configured Neon database.

## Environment variables

Backend: `SECRET_KEY`, `JWT_SECRET_KEY` (a separate signing secret is required in production), `DATABASE_URL`, `FRONTEND_ORIGINS`, `JWT_ACCESS_TOKEN_MINUTES`, `JWT_COOKIE_SECURE`, `JWT_COOKIE_SAMESITE`, `JWT_COOKIE_DOMAIN`, `RATELIMIT_STORAGE_URI`, `STORAGE_BACKEND`, `LOCAL_MEDIA_DIR`, `R2_ACCOUNT_ID`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, and `R2_ENDPOINT_URL`. For R2, set the endpoint to `https://<R2_ACCOUNT_ID>.r2.cloudflarestorage.com` and configure the bucket and scoped credentials; use `STORAGE_BACKEND=r2` in production. Local development uses `STORAGE_BACKEND=local` and writes ignored files to `backend/.local_uploads`. Frontend: `VITE_API_BASE_URL`, `VITE_CONTACT_PHONE`, `VITE_WHATSAPP_NUMBER`, `VITE_CONTACT_EMAIL`, `VITE_BUSINESS_ADDRESS`, `VITE_PRIVACY_POLICY_TEXT`, and `VITE_TERMS_TEXT`. Keep real credentials in hosting provider secret settings, never in source control. When local `SECRET_KEY` is omitted, the development server creates a random temporary key; production requires configured keys. Business contact and policy settings are public frontend values, so do not put secrets in them.

## Deployment direction

- Frontend: Cloudflare Pages, build from `frontend/` with `npm run build` and output `dist`.
- API: Render web service described by [`render.yaml`](render.yaml), using Gunicorn and `/api/health/ready`.
- Database: Neon PostgreSQL; set its connection URL as `DATABASE_URL`.
- Private and public media: Cloudflare R2, configured through the R2 variables above.

### Deployment checklist

1. Push this repository to GitHub, then create the Render service from `render.yaml`. Fill its prompted secret fields in the Render dashboard; no production credentials belong in this repository.
2. In Cloudflare Pages, connect the repository with root directory `frontend`, build command `npm ci && npm run build`, and output directory `dist`. Set `VITE_API_BASE_URL` to the final API URL ending in `/api`, and supply the real contact and policy values before publishing.
3. Use HTTPS custom domains for both apps, preferably under the same registrable domain so cookie-based staff sessions work reliably across the frontend and API. Put the exact frontend origin in Render's `FRONTEND_ORIGINS`; set the API URL in the Pages build environment.
4. Create an R2 bucket and a bucket-scoped Object Read & Write API token. Set its account ID, bucket, access key, secret, and S3 endpoint in Render. Keep the bucket private; the app serves public vehicle photos through its public media route and rental photos through staff-authenticated routes.
5. Configure a managed Redis URL for `RATELIMIT_STORAGE_URI`. Do not use the in-memory limiter with multiple Gunicorn workers or production instances.
6. Apply reviewed migrations once before routing traffic with `flask --app backend.wsgi:app db upgrade`; check them with `flask --app backend.wsgi:app db check`. Provision the owner with the documented `create-staff --role owner` command, then run `production-readiness` in the Render Shell. The Render Blueprint deliberately does not run migrations on every start.
7. Enable scheduled database backups outside the app host and rehearse restoring to a separate database. Example protected commands: `pg_dump --format=custom --no-owner "$DATABASE_URL" --file nclass-backup.dump` and `pg_restore --no-owner --clean --if-exists --dbname "$RESTORE_DATABASE_URL" nclass-backup.dump`. Store the dump in separate durable storage.
8. After deployment, verify `/api/health/ready`, catalogue loading, staff login/logout, role restrictions, enquiry submission/status lookup, CSV export, and photo upload/retrieval. Check both narrow mobile and desktop layouts before release.

The Cloudflare Pages build root/output settings follow its [official build configuration](https://developers.cloudflare.com/pages/configuration/build-configuration/). The Render Blueprint includes the supported web-service health check and secret prompts described in [Render's Blueprint reference](https://render.com/docs/blueprint-spec). Its `.python-version` is set to `3.14`, which Render supports as a version file setting ([Python version guide](https://render.com/docs/python-version)). R2 should use a bucket-scoped Object Read & Write token and the account S3 endpoint per [Cloudflare's R2 S3 guide](https://developers.cloudflare.com/r2/get-started/s3/).

## Current phase

Phases 1–7 implement the responsive public site, PostgreSQL backed catalogue and enquiries, private enquiry lookup, staff operations and access management, filtered reports, CSV export, and vehicle/rental photo workflows. Phase 8 adds 11 isolated API workflow/security tests and mobile browser checks at 390px and 360px. Phase 9 documents Render, Cloudflare Pages, Neon, R2, Redis, migrations, backup/restore, and launch checks. The connected PostgreSQL database has current migrations and one active owner. The deployment blueprint and application build are ready; production rollout still needs the deployment settings (HTTPS frontend origin, shared Redis, R2, and `APP_ENV=production`) plus real contact and legal text. The `production-readiness` command currently fails on those missing production settings while confirming the database and owner are ready. The local API test suite uses in-memory SQLite and does not modify PostgreSQL. Provision future staff interactively with `.venv/bin/flask --app backend.wsgi:app create-staff`; there is no public staff registration route. Prices, photos, specifications, contact details, and legal text remain unset until configured.
# N-Class_Journeys
