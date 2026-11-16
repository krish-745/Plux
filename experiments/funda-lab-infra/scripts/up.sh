#!/usr/bin/env bash
# Start everything: Docker Desktop -> containers -> Silo setup (idempotent) -> tailscale serve.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "No .env — run scripts/gen-secrets.sh first."; exit 1; }

if ! docker info >/dev/null 2>&1; then
  echo "Starting Docker Desktop..."; open -a Docker
  for i in $(seq 1 60); do docker info >/dev/null 2>&1 && break; sleep 3; done
  docker info >/dev/null 2>&1 || { echo "Docker did not start."; exit 1; }
fi

docker compose up -d
echo "Waiting for containers to be healthy..."
for i in $(seq 1 60); do
  bad=$(docker compose ps --format '{{.Service}} {{.Status}}' | grep -v '(healthy)' || true)
  [ -z "$bad" ] && break; sleep 5
done
docker compose ps --format 'table {{.Service}}\t{{.Status}}'
[ -z "${bad:-}" ] || { echo "Not healthy yet:"; echo "$bad"; exit 1; }

./silo/setup-silo.sh >/dev/null && echo "Silo buckets/accounts: OK"

if command -v tailscale >/dev/null && tailscale status >/dev/null 2>&1; then
  ./tailscale/serve.sh >/dev/null && echo "tailscale serve: OK"
else
  echo "WARNING: Tailscale is not running — turn it on from the menu bar, then run tailscale/serve.sh"
fi
set -a; . ./.env; set +a
echo
echo "Langfuse:     https://${PUBLIC_HOST}"
echo "Silo console: https://${PUBLIC_HOST}:8443"
echo "Silo S3 API:  https://${PUBLIC_HOST}:9443"
curl -s --max-time 15 "https://${PUBLIC_HOST}/api/public/health" && echo
