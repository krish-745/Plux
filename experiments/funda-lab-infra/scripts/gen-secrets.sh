#!/usr/bin/env bash
# Creates .env with fresh random secrets. Refuses to overwrite. Never prints values.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -e .env ] && { echo ".env already exists — not overwriting. Rotate keys per README."; exit 1; }
umask 077
h(){ openssl rand -hex "$1"; }
uuid(){ uuidgen | tr 'A-Z' 'a-z'; }
cat > .env <<ENV
PUBLIC_HOST=${PUBLIC_HOST:?set PUBLIC_HOST to your tailnet hostname first}

SILO_ROOT_USER=root-$(h 4)
SILO_ROOT_PASSWORD=$(h 20)
SILO_ADMIN_USER=admin
SILO_ADMIN_PASSWORD=$(h 20)
SILO_LANGFUSE_ACCESS_KEY=svc-langfuse
SILO_LANGFUSE_SECRET_KEY=$(h 20)

POSTGRES_USER=langfuse
POSTGRES_PASSWORD=$(h 32)
POSTGRES_DB=langfuse

CLICKHOUSE_USER=langfuse
CLICKHOUSE_PASSWORD=$(h 32)

REDIS_AUTH=$(h 32)

NEXTAUTH_SECRET=$(h 32)
SALT=$(h 32)
ENCRYPTION_KEY=$(h 32)
AUTH_DISABLE_SIGNUP=true

LANGFUSE_INIT_USER_EMAIL=${LANGFUSE_INIT_USER_EMAIL:-admin@funda.local}
LANGFUSE_INIT_USER_NAME=admin
LANGFUSE_INIT_USER_PASSWORD=$(h 16)
LANGFUSE_INIT_PROJECT_PUBLIC_KEY=pk-lf-$(uuid)
LANGFUSE_INIT_PROJECT_SECRET_KEY=sk-lf-$(uuid)
ENV
chmod 600 .env
echo "Wrote $(pwd)/.env (mode 600). Copy its values into your password manager."
