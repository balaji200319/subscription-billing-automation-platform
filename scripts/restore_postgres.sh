#!/usr/bin/env bash
# Restore a Postgres backup created by backup_postgres.sh
set -euo pipefail

if [ -z "${1-}" ]; then
  echo "Usage: $0 /path/to/backup.sql.gz"
  exit 1
fi

BACKUP_FILE="$1"
PGHOST=${PGHOST:-localhost}
PGPORT=${PGPORT:-5432}
PGUSER=${PGUSER:-postgres}
PGDATABASE=${PGDATABASE:-billingdb}

echo "Restoring $BACKUP_FILE into $PGDATABASE on $PGHOST:$PGPORT"

PGPASSWORD=${PGPASSWORD:-}
export PGPASSWORD

gunzip -c "$BACKUP_FILE" | pg_restore -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" --clean --if-exists

echo "Restore completed"
