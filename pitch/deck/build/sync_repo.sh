#!/bin/zsh
# Sync this deck into funda-interiit's `presentation` branch (a separate worktree), rebuild review/, check, commit, push.
# Usage: build/sync_repo.sh "deck: message"
set -e
MSG="${1:-deck: update}"
DECK="$(cd "$(dirname $0)/.." && pwd)"
REPO="$HOME/funda-interiit"
WT="$HOME/funda-interiit-presentation"
if [[ ! -d "$WT" ]]; then
  git -C "$REPO" fetch origin main
  if git -C "$REPO" show-ref --quiet refs/heads/presentation; then git -C "$REPO" worktree add "$WT" presentation
  else git -C "$REPO" worktree add -b presentation "$WT" origin/main; fi
fi
cd "$WT"
if [[ -n "$SYNC_PULL" ]]; then git pull --rebase origin presentation; fi
mkdir -p pitch/feedback/applied .claude/skills
rsync -a --delete --exclude '__pycache__' --exclude '.DS_Store' --exclude 'deck_overview.png' --exclude 'review_live' \
  --exclude 'build/package_src' --exclude 'build/figs_src/img' --exclude 'build/figs_src/out' --exclude 'build/figs_src/figs' \
  --exclude 'build/figs_src/**/*.pdf' --exclude 'build/figs_src/*.pdf' --exclude '*.log' --exclude 'Plux_5709.pdf' --exclude 'HANDOFF.md' --exclude 'deck_v2.html' --exclude '_*.html' --exclude 'node_modules' \
  "$DECK/" pitch/deck/
cp "$DECK/build/package_src/CLAUDE.md" pitch/CLAUDE.md
[[ -f "$DECK/Plux_5709.pdf" ]] && cp "$DECK/Plux_5709.pdf" pitch/Plux_5709.pdf   # the shareable PDF (compressed by export.sh)
cp "$DECK/build/package_src/README_repo.md" pitch/README.md
rsync -a --delete "$DECK/build/package_src/skills/plux-deck/" .claude/skills/plux-deck/
rsync -a --delete "$HOME/.claude/skills/slide-copy/" .claude/skills/slide-copy/
# repo-relative paths only: no local home paths in anything committed
grep -rIl "$HOME" pitch .claude/skills/plux-deck .claude/skills/slide-copy 2>/dev/null | while read f; do sed -i '' "s#$HOME/MID_ADOBE_5709#<submission repo>#g; s#$HOME/funda-interiit#<funda-interiit>#g; s#$HOME/#~/#g" "$f"; done
cat > pitch/.gitignore <<'EOF'
deck/Plux_5709.pdf
deck/build/figs_src/out/
deck/build/figs_src/img/
deck/build/figs_src/figs/
**/__pycache__/
EOF
[[ -f pitch/feedback/README.md ]] || echo "Drop exported review JSON here (plux-feedback-<name>.json). Claude moves applied files to applied/." > pitch/feedback/README.md
(cd pitch/deck && python3 build/package.py --no-zip)
scripts/anonymity-check.sh
git add pitch .claude/skills/plux-deck .claude/skills/slide-copy
git commit -m "$MSG" || echo "nothing to commit"
echo "committed; pushing"
