#!/usr/bin/env bash
# Idempotent: buckets, policies, admin + Langfuse service accounts. Uses Silo's bundled mc.
# Secrets are passed by env name only and never echoed.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a
docker compose exec -T \
  -e SILO_ADMIN_USER -e SILO_ADMIN_PASSWORD -e SILO_LANGFUSE_ACCESS_KEY -e SILO_LANGFUSE_SECRET_KEY \
  silo bash -s <<'IN'
set -euo pipefail
export MC_HOST_local="http://${MINIO_ROOT_USER}:${MINIO_ROOT_PASSWORD}@127.0.0.1:9000"
attach(){ mc admin policy attach local "$1" --user "$2" >/dev/null 2>&1 || true
          info="$(mc admin user info local "$2" --json)"
          [[ "$info" == *"\"$1\""* ]] || { echo "attach $1 -> $2 FAILED"; exit 1; }; }
mc mb --ignore-existing local/langfuse-events local/team-data
printf '' | mc pipe local/team-data/langfuse-exports/.keep >/dev/null
mc admin policy create local funda-langfuse-service /policies/langfuse-service.json >/dev/null
mc admin policy create local funda-teammate        /policies/teammate.json        >/dev/null
mc admin user add local "$SILO_ADMIN_USER" "$SILO_ADMIN_PASSWORD" >/dev/null
attach consoleAdmin "$SILO_ADMIN_USER"
mc admin user add local "$SILO_LANGFUSE_ACCESS_KEY" "$SILO_LANGFUSE_SECRET_KEY" >/dev/null
attach funda-langfuse-service "$SILO_LANGFUSE_ACCESS_KEY"
echo "buckets:"; mc ls local
echo "users:";   mc admin user list local
IN
