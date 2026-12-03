#!/usr/bin/env bash
# Temporarily allow Langfuse sign-up so an INVITED teammate can create their account.
# Usage: scripts/signup-window.sh open   -> teammate signs up at https://<host>/auth/sign-up
#        scripts/signup-window.sh close  -> sign-up disabled again
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  open)  v=false ;;
  close) v=true ;;
  *) echo "usage: $0 open|close"; exit 1 ;;
esac
sed -i '' "s/^AUTH_DISABLE_SIGNUP=.*/AUTH_DISABLE_SIGNUP=$v/" .env
docker compose up -d langfuse-web >/dev/null 2>&1
for i in $(seq 1 40); do [ "$(docker inspect -f '{{.State.Health.Status}}' funda-lab-langfuse-web-1)" = healthy ] && break; sleep 3; done
live=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' funda-lab-langfuse-web-1 | sed -n 's/^AUTH_DISABLE_SIGNUP=//p')
echo "Langfuse web is running with AUTH_DISABLE_SIGNUP=$live"
[ "$live" = "$v" ] || { echo "MISMATCH — check .env"; exit 1; }
if [ "$1" = open ]; then echo "Sign-up OPEN. Run '$0 close' as soon as the teammate has signed up."; fi
