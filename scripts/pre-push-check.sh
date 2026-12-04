#!/bin/bash
# pre-push-check.sh: git pre-push hook body (T180). Blocks a push that would put a branch on origin
#   - under a codex/ name (branches are wbs/<stream>.<package>-<slug>, D007), or
#   - built on the frozen prototype 1.1 without the integration base (scripts/base-check.sh).
# Deleting a codex/* ref is allowed, so the T110 archive can clear them.
# Git feeds "<local ref> <local sha> <remote ref> <remote sha>" lines on stdin.
# Installed by scripts/install-hooks.sh. Bypass only with the team's yes: git push --no-verify.
set -u
root="$(git rev-parse --show-toplevel)"
zero=0000000000000000000000000000000000000000
fail=0

while read -r local_ref local_sha remote_ref _remote_sha; do
  [ -z "${remote_ref:-}" ] && continue
  case "$remote_ref" in refs/heads/*) ;; *) continue ;; esac
  name="${remote_ref#refs/heads/}"
  [ "$local_sha" = "$zero" ] && continue          # a delete: always fine
  case "$name" in
    codex/*)
      echo "pre-push: refusing $name: branches are wbs/<stream>.<package>-<slug> (D007). Rename it, then push." >&2
      fail=1; continue ;;
    main) continue ;;
  esac
  # base-check reads a branch name; check the commit being pushed under that name.
  short="${local_ref#refs/heads/}"
  if git rev-parse -q --verify "refs/heads/$short" >/dev/null && [ "$(git rev-parse "refs/heads/$short")" = "$local_sha" ]; then
    target="$short"
  else
    target="$local_sha"
  fi
  if ! out=$(bash "$root/scripts/base-check.sh" "$target" 2>&1); then
    echo "pre-push: refusing $name:" >&2
    echo "$out" | grep -v '^OK' >&2
    fail=1
  fi
done

exit $fail
