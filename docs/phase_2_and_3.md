Phase 2: Database Design

What was added:
- SQLAlchemy models (backend/app/models.py) defining users, roles, permissions, customers, plans, subscriptions, billing_cycles, invoices, invoice_items, payments, payment_retries, notifications, email_logs, audit_logs, system_settings
- Async SQLAlchemy session factory (backend/app/db/session.py)
- Alembic environment and initial migration (backend/alembic/*)
- /api/v1/db-health endpoint to verify DB connectivity (backend/app/main.py)

Notes:
- UUID server defaults in migrations use gen_random_uuid(); ensure pgcrypto or uuid-ossp extension exists on Postgres.

Phase 3: Authentication (implemented)

What was added:
- Pydantic schemas for auth (backend/app/schemas/auth.py)
- Security helpers for password hashing and JWT generation (backend/app/core/security.py)
- User repository (backend/app/repositories/user_repository.py)
- RefreshToken model added to models (backend/app/models.py)
- Alembic migration to create refresh_tokens table (backend/alembic/versions/0002_refresh_tokens.py)
- Auth routes (backend/app/routes/auth.py):
  - POST /api/v1/auth/register  (register new user)
  - POST /api/v1/auth/login     (returns access_token and refresh_token)
  - POST /api/v1/auth/refresh   (rotate refresh token)
  - POST /api/v1/auth/logout    (revoke refresh token)
  - POST /api/v1/auth/forgot-password (placeholder)
  - POST /api/v1/auth/reset-password  (placeholder)
  - GET  /api/v1/auth/verify-email    (placeholder)
- Frontend login page demo (frontend/src/pages/Login.tsx) and wired into App
- Integration tests: tests/test_auth.py (register + login)

How tokens work (basic flow):
- Access token: JWT signed with SECRET_KEY, short expiry (15 minutes)
- Refresh token: JWT signed with SECRET_KEY, longer expiry (30 days). Stored in refresh_tokens table so it can be revoked.
- On refresh, old refresh token is revoked and a new one created (rotation).

How to test locally:
1. Start the DB and Redis (docker compose up --build)
2. Create Postgres extension if needed (see README)
3. Run alembic migrations:
   cd backend
   alembic -c alembic/alembic.ini upgrade head
4. Start backend (the docker compose starts it). Verify endpoints:
   - GET /health
   - GET /api/v1/db-health
   - POST /api/v1/auth/register
   - POST /api/v1/auth/login
5. Run tests:
   pytest -q tests/test_health.py tests/test_auth.py

Security notes / TODOs:
- Email verification & password reset flows need secure token generation and email sending (Celery / SMTP integration planned in later phases).
- Rate limiting, account lockout and stronger brute-force protections must be added.
- Refresh token storage is minimal – consider storing a fingerprint (device info) and additional metadata.
- Secrets (SECRET_KEY) must be a high-entropy value in production and not stored in source control.

Next: Phase 4 (Customer Management) — will implement CRUD for customers with validation, pagination, search, and frontend pages.

Ask: Proceed to Phase 4 (Customer Management)?
