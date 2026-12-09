#!/usr/bin/env bash
# Render chosen v2 slides to PNG: bash pitch/deck_v2/shot.sh <outdir> 2 5 11
out="$1"; shift; mkdir -p "$out"
html="$(cd "$(dirname "$0")/../deck" && pwd -W)/deck_v2.html"
for n in "$@"; do
  "/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --disable-gpu --hide-scrollbars --window-size=1920,1080 \
    --virtual-time-budget=4000 --screenshot="$out/s-$n.png" "file:///$html?only=$n" >/dev/null 2>&1
  echo "$out/s-$n.png"
done
