#!/bin/bash
# test-pre-push-check.sh: T180's check. In a throwaway repo, a codex/ push is refused, a wbs/ push and a
# codex/ delete pass, and install-hooks.sh keeps the old hook and makes a real `git push` to codex/ fail.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
fails=0
ok()  { echo "PASS $1"; }
bad() { echo "FAIL $1"; fails=$((fails+1)); }

git init -q --bare "$tmp/origin.git"
git init -q "$tmp/w" && cd "$tmp/w"
git config user.email t@example.invalid; git config user.name t; git config commit.gpgsign false
mkdir scripts && cp "$here/pre-push-check.sh" "$here/base-check.sh" "$here/install-hooks.sh" scripts/
git add -A && git commit -qm init
git remote add origin "$tmp/origin.git"
git push -q origin HEAD:refs/heads/main 2>/dev/null
git fetch -q origin
sha=$(git rev-parse HEAD); zero=0000000000000000000000000000000000000000

printf 'refs/heads/x %s refs/heads/codex/foo %s\n' "$sha" "$zero" | bash scripts/pre-push-check.sh origin url 2>/dev/null \
  && bad "codex/ push refused" || ok "codex/ push refused"
git branch -q wbs/1.99-ok
printf 'refs/heads/wbs/1.99-ok %s refs/heads/wbs/1.99-ok %s\n' "$sha" "$zero" | bash scripts/pre-push-check.sh origin url >/dev/null 2>&1 \
  && ok "wbs/ push allowed" || bad "wbs/ push allowed"
printf '(delete) %s refs/heads/codex/foo %s\n' "$zero" "$sha" | bash scripts/pre-push-check.sh origin url >/dev/null 2>&1 \
  && ok "codex/ delete allowed" || bad "codex/ delete allowed"

# End to end: an existing hook stays in the chain and sees the same stdin.
printf '#!/bin/sh\ncat > "%s/chained.seen"\n' "$tmp" > .git/hooks/pre-push && chmod +x .git/hooks/pre-push
bash scripts/install-hooks.sh >/dev/null && bash scripts/install-hooks.sh | grep -q already && ok "install is idempotent" || bad "install is idempotent"
git push -q origin HEAD:refs/heads/codex/foo 2>/dev/null && bad "real push to codex/ blocked" || ok "real push to codex/ blocked"
git ls-remote origin 'refs/heads/codex/*' | grep -q . && bad "nothing reached origin" || ok "nothing reached origin"
git push -q origin wbs/1.99-ok 2>/dev/null && ok "real wbs/ push goes through" || bad "real wbs/ push goes through"
grep -q 'refs/heads/wbs/1.99-ok' "$tmp/chained.seen" 2>/dev/null && ok "old hook still runs with stdin" || bad "old hook still runs with stdin"

[ $fails -eq 0 ] && echo "OK pre-push check" || echo "$fails failed"
exit $fails
