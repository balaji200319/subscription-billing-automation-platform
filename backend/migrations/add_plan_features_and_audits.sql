-- Migration: add plan_features, plan_addons, plan_audit_logs and plan fields
-- Run these statements in your DB migration tool or Alembic env.

BEGIN;

-- Add created_by and updated_at to plans table
ALTER TABLE plans
    ADD COLUMN IF NOT EXISTS created_by UUID NULL,
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP NULL;

-- Create plan_features table
CREATE TABLE IF NOT EXISTS plan_features (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
    key VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    limit INTEGER,
    unit VARCHAR(50),
    created_at TIMESTAMP DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_plan_features_plan_id ON plan_features(plan_id);
CREATE INDEX IF NOT EXISTS idx_plan_features_key ON plan_features(key);

-- Create plan_addons table
CREATE TABLE IF NOT EXISTS plan_addons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
    code VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    price NUMERIC(10,2) NOT NULL DEFAULT 0,
    description TEXT,
    created_at TIMESTAMP DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_plan_addons_plan_id ON plan_addons(plan_id);
CREATE INDEX IF NOT EXISTS idx_plan_addons_code ON plan_addons(code);

-- Create plan_audit_logs table
CREATE TABLE IF NOT EXISTS plan_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id UUID REFERENCES plans(id) ON DELETE SET NULL,
    actor_id UUID,
    action VARCHAR(255) NOT NULL,
    detail TEXT,
    created_at TIMESTAMP DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_plan_audit_logs_plan_id ON plan_audit_logs(plan_id);

COMMIT;

-- Notes:
-- - gen_random_uuid() is provided by the pgcrypto extension; if unavailable, replace with uuid_generate_v4() or client-side generation.
-- - Ensure your Alembic env.py is configured to run raw SQL or translate these to SQLAlchemy operations.
-- - Backfill: consider creating plan_versions entries for existing plans to preserve history before enabling versioning.
