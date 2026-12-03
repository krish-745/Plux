#!/usr/bin/env bash
# Usage: silo/add-teammate.sh member-01
# Creates (or re-keys) a role-named Silo account with the funda-teammate policy.
# The secret is appended to silo/members.local (mode 600) and never printed.
set -euo pipefail
cd "$(dirname "$0")/.."
name="${1:-}"
[[ "$name" =~ ^member-[0-9]{2,3}$ ]] || { echo "usage: $0 member-NN  (role names only, no personal names)"; exit 1; }
umask 077
export MEMBER_NAME="$name" MEMBER_SECRET="$(openssl rand -hex 20)"
docker compose exec -T -e MEMBER_NAME -e MEMBER_SECRET silo bash -s <<'IN'
set -euo pipefail
export MC_HOST_local="http://${MINIO_ROOT_USER}:${MINIO_ROOT_PASSWORD}@127.0.0.1:9000"
mc admin user add local "$MEMBER_NAME" "$MEMBER_SECRET" >/dev/null
mc admin policy attach local funda-teammate --user "$MEMBER_NAME" >/dev/null 2>&1 || true
info="$(mc admin user info local "$MEMBER_NAME" --json)"; [[ "$info" == *'"funda-teammate"'* ]]
IN
touch silo/members.local; chmod 600 silo/members.local
grep -v "^${name}=" silo/members.local > silo/members.local.tmp || true
printf '%s=%s\n' "$name" "$MEMBER_SECRET" >> silo/members.local.tmp
mv silo/members.local.tmp silo/members.local; chmod 600 silo/members.local
echo "Created/updated Silo user '$name'. Access key = $name; secret stored in $(pwd)/silo/members.local"
echo "Share it via the password manager, then optionally delete the line."
