#!/bin/sh
# Frontend-backend contract check. Exit 1 on a new orphan either way. Uses `python` (not python3).
cd "$(dirname "$0")/.." && LLM_FAKE=1 python scripts/contract_check.py "$@"
