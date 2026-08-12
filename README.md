# Recurring Revenue / Subscription Billing Automation Platform

Phase 1: Project Initialization

This repository contains the skeleton for the Subscription Billing Automation Platform.

Quick start (requires Docker and Docker Compose):

1. Copy .env.example to .env and update secrets.

2. Build and start services:

   docker compose up --build

3. Backend API: http://localhost:8000
   - OpenAPI: http://localhost:8000/docs

4. Frontend (Vite dev server): http://localhost:3000

What's included in Phase 1:
- Project folder structure
- docker-compose with PostgreSQL and Redis
- Minimal FastAPI backend scaffold
- Minimal React + Vite frontend scaffold

Phase 1 completed. Phase 2 (Database schema) and Phase 3 (Authentication) scaffolds have been added in this branch. See docs/phase_2_and_3.md for details and instructions.

Next steps: run database migrations and start services as described below.

- Ensure .env contains DATABASE_URL pointing to the Postgres service (docker compose sets this up by default).
- Create required Postgres extensions for UUID generation inside the database before running migrations (connect to Postgres and run one of the following depending on availability):
  - CREATE EXTENSION IF NOT EXISTS "pgcrypto";  -- for gen_random_uuid()
  - OR CREATE EXTENSION IF NOT EXISTS "uuid-ossp"; -- for uuid_generate_v4()

Run migrations (from repository root):
  cd backend
  alembic -c alembic/alembic.ini upgrade head

Start services:
  docker compose up --build

Run tests (after services are up):
  pytest -q tests/test_health.py tests/test_auth.py

For details of what was added in Phase 2 & 3, see docs/phase_2_and_3.md.

