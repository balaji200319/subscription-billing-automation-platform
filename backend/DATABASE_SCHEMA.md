Database Schema — Billing Automation Backend

This file summarizes the core tables and relationships implemented in SQLAlchemy models.

Key entities
------------
- users (users)
  - id (UUID), email, hashed_password, is_active, two_factor_enabled, two_factor_secret, created_at

- roles / permissions / user_roles / role_permissions
  - RBAC primitives; roles assigned to users via user_roles; permissions associated with roles via role_permissions

- customers (customers)
  - id (UUID), name, email, phone, billing_address, shipping_address, country, tax_id, status, archived, created_at
  - relationships: subscriptions, tags (many-to-many via customer_tag_rel), notes, documents, timeline

- plans (plans)
  - id (UUID), name, slug, price, billing_cycle, active

- subscriptions (subscriptions)
  - id (UUID), customer_id, plan_id, status, trial_end, start_date, end_date, auto_renew, cancel_at_period_end
  - relations: billing_cycles

- billing_cycles (billing_cycles)
  - id (UUID), subscription_id, period_start, period_end, due_date, invoiced

- invoices (invoices) and invoice_items (invoice_items)
  - invoice_number, customer_id, subscription_id, issued_at, due_date, subtotal, tax, discount, total, status
  - invoice_items: description, quantity, unit_price, total

- payments (payments)
  - id (UUID), invoice_id, amount, currency, status, provider, provider_txn_id, created_at

- payment_methods (payment_methods)
  - saved tokens for providers (provider, token, last4, exp_month, exp_year, is_default)

- payment_retries (payment_retries)
  - persistence for retry attempts: payment_id, attempt, last_attempt_at, next_attempt_at, status

- notifications (notifications)
  - user_id, customer_id, type, payload, read, created_at

- api_keys (api_keys) [added]
  - id (UUID), key (unique), description, owner_id, active, revoked, created_at, last_used_at

- email_logs (email_logs), audit_logs (audit_logs), system_settings (system_settings), refresh_tokens (refresh_tokens)

Supporting tables
-----------------
- tags (tags), customer_tag_rel
- customer_notes
- customer_documents
- activity_timeline
- login_history, devices

Constraints & Indexes
---------------------
- Indexes on users.email, customers.email, plans.slug, invoices.invoice_number
- Foreign keys reference users, customers, subscriptions, plans as appropriate

Migrations
----------
- Alembic versions are included under backend/alembic/versions (e.g., 0003_customer_enhancements, 0004_add_invoices, 0005_add_payment_methods, 0006_add_payment_retries, 0007_add_api_keys)
- Before running Alembic, ensure Postgres extensions required (e.g. pgcrypto for gen_random_uuid()) are enabled:
  psql -c "CREATE EXTENSION IF NOT EXISTS pgcrypto;"

Notes
-----
- The schema is normalized for auditability and extensibility.
- For large-scale deployments consider partitioning or archival strategies for logs, email_logs, and audit_logs to keep primary tables performant.
