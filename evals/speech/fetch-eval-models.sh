#!/usr/bin/env sh
# R-100 (PRD v2 05b): fetch the models the STT test compares into evals/out/speech-models/, checked by SHA-256 against
# eval-models.lock. Dev-time only: the app never runs this, and nothing here goes into an image.
#   sh evals/speech/fetch-eval-models.sh
set -eu
cd "$(dirname "$0")"
OUT=../out/speech-models
mkdir -p "$OUT"
grep -v '^#' eval-models.lock | grep -v '^\s*$' | while read -r repo rev path sha; do
  dest="$OUT/$repo/$path"; mkdir -p "$(dirname "$dest")"
  if [ -f "$dest" ] && [ "$(shasum -a 256 "$dest" | cut -d' ' -f1)" = "$sha" ]; then echo "have $repo/$path"; continue; fi
  curl -fsSL "https://huggingface.co/$repo/resolve/$rev/$path" -o "$dest"
  got=$(shasum -a 256 "$dest" | cut -d' ' -f1)
  [ "$got" = "$sha" ] || { echo "SHA-256 mismatch for $repo/$path" >&2; exit 1; }
  echo "ok $repo/$path"
done
