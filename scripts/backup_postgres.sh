#!/usr/bin/env bash
# Simple Postgres backup script for docker-compose environment
# Requires: pg_dump in PATH and access to container network (run from host where docker-compose runs)

set -euo pipefail

TIMESTAMP=$(date +"%Y%m%dT%H%M%S")
OUT_DIR="./backups"
mkdir -p "$OUT_DIR"

PGHOST=${PGHOST:-localhost}
PGPORT=${PGPORT:-5432}
PGUSER=${PGUSER:-postgres}
PGDATABASE=${PGDATABASE:-billingdb}

FILENAME="$OUT_DIR/${PGDATABASE}_backup_${TIMESTAMP}.sql.gz"

echo "Backing up $PGDATABASE from $PGHOST:$PGPORT as $PGUSER -> $FILENAME"

PGPASSWORD=${PGPASSWORD:-}
export PGPASSWORD

pg_dump -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -F c "$PGDATABASE" | gzip > "$FILENAME"

echo "Backup completed: $FILENAME"
