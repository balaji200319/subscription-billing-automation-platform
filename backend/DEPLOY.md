Deployment & DevOps Guide

Overview
--------
This guide outlines Docker, Compose, CI, healthchecks, monitoring, logging, and backup strategy for the Billing platform.

Docker & Compose
-----------------
- docker-compose.yml (root) includes services: db (Postgres), redis, backend, worker, beat, frontend.
- Healthchecks added for db (pg_isready), redis (PING), and backend (/health endpoint).
- Backend uses JSON-file log driver with rotation. For production, use centralized logging (ELK/CloudWatch/Datadog).

Environment
-----------
- Copy backend/.env.example -> backend/.env and fill secrets.
- Use a secrets manager (Vault, AWS SSM, or GitHub Secrets) for CI and production.

CI / GitHub Actions
-------------------
- A CI workflow is provided at backend/ci.yml (move to .github/workflows/ci.yml to enable in repo).
- The workflow runs tests against ephemeral Postgres and Redis services.

Backups
-------
- scripts/backup_postgres.sh and scripts/restore_postgres.sh provide simple host-based backup/restore using pg_dump/pg_restore.
- A GitHub Actions scheduled workflow template is provided at backend/backup_workflow.yml (move to .github/workflows/backup.yml and configure secrets) which creates a daily backup and uploads it as a workflow artifact.

Health Checks & Monitoring
--------------------------
- /health endpoint exists for readiness checks.
- Optional Prometheus instrumentation is enabled when prometheus-fastapi-instrumentator is installed (exposes /metrics).
  - Install in requirements and enable scraping by Prometheus.
- For production monitoring, run Prometheus + Grafana, and use alerting for failed healthchecks, high error rates, and task failures.

Logging
-------
- Log format: JSON-file driver for docker-compose with size rotation.
- For production, forward logs to central logging using a sidecar or log shipper (Filebeat, Fluentd) to ELK/Cloud logging.
- Ensure sensitive details are redacted in logs (tokens, card data). Use structured logging (JSON) at INFO/ERROR levels.

Backup Strategy
---------------
- Daily backups with retention (e.g., keep 7 daily backups, weekly monthly snapshots).
- Store backups offsite (S3 or other durable storage) and encrypt at rest.
- Periodically perform restore drills to verify backup integrity.

Security & Secrets
------------------
- Use environment variables for runtime configuration; do NOT commit .env files.
- Store secrets in a dedicated manager and inject them via CI/CD or deployment tooling.

Recommendations
---------------
- Replace in-memory rate limiter with Redis-based limiter for distributed deployments.
- Add provider webhook verification for payment gateways and rotate webhook secrets.
- Use IAM roles or service accounts for S3/Cloud access in production.
- Configure resource limits and autoscaling in Kubernetes for production.

Contact
-------
For any issues during deployment, inspect logs for backend, worker, and beat, and check Redis/Postgres health. Continuous monitoring and alerting are recommended.
