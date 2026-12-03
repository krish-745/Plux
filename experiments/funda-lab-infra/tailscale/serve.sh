#!/usr/bin/env bash
# Publish local services on the tailnet only (HTTPS, background, persists across restarts).
# Never use `tailscale funnel`.
set -euo pipefail
cd "$(dirname "$0")/.."; [ -f .env ] && { set -a; . ./.env; set +a; }
tailscale serve --bg --https=443  "http://127.0.0.1:${LANGFUSE_WEB_PORT:-3100}"   # Langfuse web
tailscale serve --bg --https=8443 http://127.0.0.1:9001   # Silo console
tailscale serve --bg --https=9443 http://127.0.0.1:9000   # Silo S3 API
tailscale serve status
tailscale funnel status
