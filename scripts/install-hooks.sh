#!/bin/bash
# install-hooks.sh: put scripts/pre-push-check.sh in front of this clone's pre-push hook (T180).
# Keeps whatever hook is there (Entire's chain included) and runs it after the check, with the same stdin.
# Safe to run again: it does nothing when the check is already installed. Worktrees share the hook.
set -eu
hooks="$(git rev-parse --git-common-dir)/hooks"
mkdir -p "$hooks"
hook="$hooks/pre-push"
marker="# funda pre-push-check (T180)"

if [ -f "$hook" ] && grep -qF "$marker" "$hook"; then
  echo "pre-push check already installed"; exit 0
fi
[ -f "$hook" ] && mv "$hook" "$hook.funda-chained"

cat > "$hook" <<EOF
#!/bin/sh
$marker
# Runs the team's branch check, then the hook that was here before (pre-push.funda-chained).
input=\$(cat)
top=\$(git rev-parse --show-toplevel)
if [ -f "\$top/scripts/pre-push-check.sh" ]; then
  printf '%s\n' "\$input" | bash "\$top/scripts/pre-push-check.sh" "\$@" || exit 1
fi
chained="\$(dirname "\$0")/pre-push.funda-chained"
if [ -x "\$chained" ]; then printf '%s\n' "\$input" | "\$chained" "\$@"; exit \$?; fi
exit 0
EOF
chmod +x "$hook"
echo "pre-push check installed in $hook"
