#!/usr/bin/env bash
# Stop containers. Data volumes are KEPT. Add --serve-off to also unpublish from the tailnet.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose down          # never -v: that would delete all data
if [ "${1:-}" = "--serve-off" ]; then tailscale serve reset && echo "tailscale serve: removed"; fi
echo "Stopped. Data is kept in Docker volumes (funda-lab_*). Start again with scripts/up.sh"
