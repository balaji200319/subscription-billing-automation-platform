Billing Automation API — Reference

Overview
--------
This document summarizes the main REST APIs exposed by the backend. FastAPI exposes a full OpenAPI/Swagger UI at /docs and the raw OpenAPI JSON at /openapi.json.

Versioning
----------
All public endpoints are prefixed with /api/v1/ unless otherwise noted. Maintain backward compatibility when evolving endpoints; create /api/v2/ for breaking changes.

Authentication
--------------
- Primary auth: JWT (OAuth2 password flow) — send Authorization: Bearer <token>
- Admin-only routes: require_admin dependency (role==admin)
- API keys: service-to-service keys accepted via X-API-Key header. Use app.core.api_key.require_api_key dependency to protect endpoints.

Consistent error format
-----------------------
Errors return a top-level object with an "error" key. Examples:
{
  "error": {
    "type": "validation_error",
    "status_code": 422,
    "detail": "Validation failed",
    "errors": [ { "loc": "body.email", "msg": "field required", "type": "value_error.missing" } ]
  }
}

Main endpoint groups
--------------------
- Auth
  - POST /api/v1/auth/login — obtain JWT (email + password)
  - POST /api/v1/auth/refresh — refresh token
  - POST /api/v1/auth/2fa/setup — (auth) generate TOTP provisioning URI
  - POST /api/v1/auth/2fa/verify — (auth) verify TOTP and enable 2FA
  - POST /api/v1/auth/2fa/disable — (auth) disable 2FA

- Customers
  - GET /api/v1/customers — list (filters, pagination)
  - POST /api/v1/customers — create
  - GET /api/v1/customers/{id} — retrieve
  - PUT /api/v1/customers/{id} — update
  - DELETE /api/v1/customers/{id} — delete (soft)
  - POST /api/v1/customers/import — CSV bulk import (background)
  - GET /api/v1/customers/export — CSV export (streaming or background)
  - POST /api/v1/customers/{id}/documents — upload document
  - GET /api/v1/customers/{id}/timeline — activity timeline
  - POST /api/v1/customers/{id}/notes — add note

- Plans
  - CRUD endpoints at /api/v1/plans

- Subscriptions
  - POST /api/v1/subscriptions — create
  - PUT /api/v1/subscriptions/{id} — update
  - POST /api/v1/subscriptions/{id}/cancel
  - POST /api/v1/subscriptions/{id}/resume
  - POST /api/v1/subscriptions/{id}/pause
  - POST /api/v1/subscriptions/{id}/change-plan
  - GET /api/v1/subscriptions — list & filters

- Billing
  - POST /api/v1/billing/run — trigger billing engine (admin)
  - POST /api/v1/billing/schedule — schedule billing tasks (via Celery beat)

- Invoices
  - GET /api/v1/invoices — list
  - POST /api/v1/invoices — create (manual draft)
  - GET /api/v1/invoices/{id}/download — PDF download
  - POST /api/v1/invoices/{id}/send — email invoice
  - POST /api/v1/invoices/{id}/mark-paid
  - POST /api/v1/invoices/{id}/cancel

- Payments
  - POST /api/v1/payments/charge — charge invoice using saved method or token
  - POST /api/v1/payments/{id}/refund — refund (full/partial)
  - GET /api/v1/payments — list
  - POST /api/v1/payment-methods — save payment method

- Retries
  - POST /api/v1/retries/run — run payment retry processing (admin / scheduled)

- Notifications
  - POST /api/v1/notifications/send — send notification (email/sms/push/in-app)
  - GET /api/v1/notifications — list user notifications

- Reports & Admin
  - GET /api/v1/reports/revenue — MRR/ARR time series
  - GET /api/v1/reports/churn — churn metrics
  - GET /api/v1/admin/dashboard — overview metrics

- API Keys (Admin)
  - POST /api/v1/admin/api-keys — create a new API key (admin)
  - GET /api/v1/admin/api-keys — list keys (admin)
  - POST /api/v1/admin/api-keys/{id}/revoke — revoke key (admin)
  - DELETE /api/v1/admin/api-keys/{id} — delete (admin)

- Webhooks
  - POST /api/v1/webhooks/stripe — Stripe events (verify signature if configured)
  - POST /api/v1/webhooks/paypal — PayPal events
  - POST /api/v1/webhooks/razorpay — Razorpay events

OpenAPI / Swagger
-----------------
FastAPI exposes interactive docs at /docs (Swagger UI) and /redoc (ReDoc). Use these to explore schemas and try endpoints.

Validation & Schemas
--------------------
All request/response shapes use Pydantic models. Routes validate and return consistent error shapes via global exception handlers.

API Key usage
-------------
To call endpoints secured with API Key, include header:
X-API-Key: <your-api-key>

Webhooks & Security
-------------------
- Configure STRIPE_WEBHOOK_SECRET, RAZORPAY_WEBHOOK_SECRET, PAYPAL settings in environment or secrets manager.
- Implement provider SDK signature verification in production to avoid forgery.

Notes
-----
- This is a living document. Use /openapi.json to generate client SDKs or keep documentation synchronized with route changes.