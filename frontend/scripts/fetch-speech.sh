#!/usr/bin/env sh
# Build-time only: puts the Board's speech-to-text assets under public/speech/ (gitignored), so the running app loads
# nothing from any other host (PS section 5). Same lock rows and layout as prototype/web/scripts/fetch-speech-models.sh:
#   public/speech/models/<repo>/...   Parakeet TDT 0.6B v2 int8 (about 0.66 GB), checked by SHA-256
#   public/speech/ort-parakeet/       parakeet.js's onnxruntime-web WASM (its default is a CDN)
#   public/speech/manifest.json       what is here; src/voice/stt.ts offers the mic only when Parakeet is listed
# A file already present with the right hash is kept, so a re-run downloads nothing.
set -eu
cd "$(dirname "$0")/.."
OUT=public/speech
REPO=ysdede/parakeet-tdt-0.6b-v2-onnx
REV=db4a768f5795e0f508187a34241fbeeef6ebb0d3
mkdir -p "$OUT/models/$REPO" "$OUT/ort-parakeet"
ORT=$(ls -d node_modules/.pnpm/onnxruntime-web@*/node_modules/onnxruntime-web/dist | tail -1)
cp "$ORT"/ort-wasm-simd-threaded.jsep.wasm "$ORT"/ort-wasm-simd-threaded.jsep.mjs "$OUT/ort-parakeet/"
sha() { shasum -a 256 "$1" 2>/dev/null | cut -d' ' -f1; }
while read -r path want; do
  dest="$OUT/models/$REPO/$path"
  if [ -f "$dest" ] && [ "$(sha "$dest")" = "$want" ]; then echo "have $path"; continue; fi
  curl -fsSL "https://huggingface.co/$REPO/resolve/$REV/$path" -o "$dest.part"
  [ "$(sha "$dest.part")" = "$want" ] || { echo "SHA-256 mismatch for $path" >&2; rm -f "$dest.part"; exit 1; }
  mv "$dest.part" "$dest"
  echo "ok $path"
done <<EOF
config.json 562aedb0b804acbeb4e04215de190846c37e0bb239b696376df69d555785373a
vocab.txt d5b4ca312b07f10cc89b6ff1f500201b5bd826dc3f9500c115caeb36c0b10831
encoder-model.int8.onnx 3e0581fda6ab843888b51e56d7ee78b6d5bc3237ec113af1f732d1d5286aa155
decoder_joint-model.int8.onnx a449f49acd68979d418651dd2dcb737cc0f1bf0225e009e29ee326354edbf7d3
EOF
echo "{\"models\": [\"$REPO\"]}" > "$OUT/manifest.json"
echo "speech assets in $OUT"
