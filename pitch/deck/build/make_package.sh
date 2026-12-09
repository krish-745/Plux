#!/bin/zsh
# Stage a shareable copy of the deck as ../../Plux_deck_package/ and zip it.
set -e
DECK="$(cd "$(dirname $0)/.." && pwd)"
PKG="$(dirname "$DECK")/Plux_deck_package"
rm -rf "$PKG"; mkdir -p "$PKG/skills"
rsync -a --exclude '__pycache__' --exclude '.DS_Store' --exclude 'deck_overview.png' --exclude 'build/package_src' --exclude 'build/figs_src/img' --exclude 'build/figs_src/out' --exclude 'build/figs_src/figs' --exclude 'build/figs_src/**/*.pdf' --exclude 'build/figs_src/*.pdf' --exclude '*.log' "$DECK/" "$PKG/deck/"
cp "$DECK/build/package_src/HANDOFF.md" "$PKG/"
cp -R "$DECK/build/package_src/skills/plux-deck" "$PKG/skills/"
cp -R "$HOME/.claude/skills/slide-copy" "$PKG/skills/"
cd "$PKG/deck" && python3 build/package.py
