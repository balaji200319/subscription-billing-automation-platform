Billing Automation Backend — README

Overview
--------
This repository contains the backend for the Recurring Revenue & Subscription Billing Automation platform built with FastAPI, SQLAlchemy (async), Alembic migrations, and Celery for background jobs.

Key features
------------
- Customer & subscription management
- Billing cycle engine and invoice generation (PDF)
- Payment gateway adapters (Stripe, Razorpay, PayPal — adapters optional)
- Automated payment retry rules
- Notifications (email/SMS/push/in-app)
- RBAC and API keys
- Background workers (Celery + Redis)
- Exports (CSV/XLSX/PDF) and reports

Quickstart (development)
------------------------
1. Copy example env and edit:
   cp backend/.env.example backend/.env
   Edit backend/.env to suit your environment.

2. Start services with Docker Compose:
   docker-compose up --build
   - This starts Postgres, Redis, backend (UVicorn), Celery worker and beat, and frontend (if present).

3. Apply migrations (once DB is ready):
   # ensure pgcrypto extension exists
   docker-compose exec db psql -U $POSTGRES_USER -d $POSTGRES_DB -c "CREATE EXTENSION IF NOT EXISTS pgcrypto;"
   # run Alembic from backend container or locally
   docker-compose exec backend alembic -c alembic/alembic.ini upgrade head

4. Visit API docs:
   http://localhost:8000/docs  (Swagger UI)

Running locally without Docker
-----------------------------
- Create a Python 3.11 venv and install dependencies:
  python -m venv .venv
  .venv\Scripts\activate
  pip install -r backend/requirements.txt
- Ensure Postgres and Redis are available and configure DATABASE_URL and REDIS_URL in environment.
- Run migrations and start the app with Uvicorn.

Background workers
------------------
- Celery worker: celery -A app.celery_app.celery_app worker --loglevel=info
- Celery beat: celery -A app.celery_app.celery_app beat --loglevel=info
- Use Redis as broker/result backend configured via CELERY_BROKER_URL/CELERY_RESULT_BACKEND in .env

Testing
-------
- Unit tests included under backend/tests/. Run tests with pytest from the backend directory:
  cd backend
  pytest -q
- CI workflow template exists at backend/ci.yml (move to .github/workflows/ci.yml to enable)

Migrations
----------
- Alembic config is under backend/alembic. Add new revision with:
  alembic -c backend/alembic/alembic.ini revision -m "your message" --autogenerate
- Apply migrations:
  alembic -c backend/alembic/alembic.ini upgrade head

Monitoring & Logging
--------------------
- Optional Prometheus instrumentation (install prometheus-fastapi-instrumentator). When enabled, metrics are exposed at /metrics.
- Docker Compose uses JSON-file logging with rotation. In production, forward logs to centralized logging (ELK, Datadog, CloudWatch).

Backups
-------
- scripts/backup_postgres.sh and scripts/restore_postgres.sh provide simple host-based backup/restore using pg_dump/pg_restore.
- A scheduled GitHub Actions backup template is included; for production use a dedicated backup job to S3 or managed DB snapshots.

Security
--------
- API keys supported (X-API-Key header) for service-to-service calls.
- Webhook endpoints exist; configure provider secrets and implement signature verification for production.
- Two-factor auth (TOTP) scaffold included; install pyotp to enable.
- Do not store secrets in repository. Use secret manager in production.

Operational notes
-----------------
- Replace the in-process rate limiter with a distributed limiter (Redis) for multi-instance deployments.
- Ensure Celery workers and beat are monitored and restarted on failure.
- Rotate API keys and webhook secrets on a schedule.

Contributing
------------
- Follow the layered architecture: routes → services → repositories → models.
- Add migrations for any schema change and include tests for new behavior.

Support
-------
For help: inspect backend logs (docker-compose logs -f backend) and worker logs (docker-compose logs -f worker). Check Redis and Postgres health endpoints and Celery task queues for failures.

Files of interest
-----------------
- backend/app/main.py — application entry
- backend/app/models.py, backend/app/models_extras.py — SQLAlchemy models
- backend/app/services — business logic
- backend/app/repositories — DB access
- backend/app/routes — API endpoints
- backend/alembic — DB migrations
- backend/app/celery_app.py — Celery configuration

License & attribution
---------------------
- This project includes many templates and adapters. Verify third-party license compatibility for production use.

