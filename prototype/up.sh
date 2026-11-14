#!/usr/bin/env sh
# Prototype 1, end to end: Postgres (+ graph seed), API, web, Adminer.
#   sh prototype/up.sh          build and start, then open http://localhost:3000
#   sh prototype/up.sh down     stop (data kept)
#   sh prototype/up.sh reset    stop and wipe data (next start re-seeds)
# Needs prototype/.env with LLM_MODEL and LLM_API_KEY (see PrototypePlan_v1 section 1). Without a key it still runs;
# every explanation and reply falls back to wording built from the plan.
set -e
cd "$(dirname "$0")"
[ -f .env ] || { echo "prototype/.env is missing: copy the block in docs/architecture/PrototypePlan_v1.md section 1"; exit 1; }
case "${1:-up}" in
  down)  docker compose --profile app down ;;
  reset) docker compose --profile app down -v ;;
  *)     docker compose --profile app up --build -d
         echo "Waiting for the API (first start loads the graph and makes the first plans)..."
         i=0; until curl -sf http://localhost:8000/api/health >/dev/null; do i=$((i+1)); [ $i -gt 90 ] && { docker compose logs api | tail -30; exit 1; }; sleep 2; done
         echo "Ready: app http://localhost:3000 · API http://localhost:8000/docs · database viewer http://localhost:8080" ;;
esac
