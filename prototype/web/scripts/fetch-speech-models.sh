#!/usr/bin/env sh
# Build-time only (Part 5 v3, v4): put every speech asset under public/speech/, from our lock files, so the running app
# loads nothing from any other host.
#   public/speech/models/<repo>/...   Moonshine and Whisper Hinglish (speech in), Kokoro (speech out), checked by SHA-256 against speech-models.lock
#   public/speech/ort/                onnxruntime-web WASM for Transformers.js (its default is a CDN)
#   public/speech/vad/                the voice-activity worklet and Silero model (MIT), and its own runtime in ort/
#   public/speech/manifest.json       what was fetched; the client offers speech only if its models are listed, and
#                                     Admin > System shows each file's size for its download progress
# SPEECH_MODELS=none skips the models (the manifest then lists none, and no speech control renders).
set -eu
cd "$(dirname "$0")/.."
OUT=public/speech
rm -rf "$OUT" && mkdir -p "$OUT/models" "$OUT/ort" "$OUT/vad/ort"
cp node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.jsep.wasm node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.jsep.mjs "$OUT/ort/"
VAD=node_modules/@ricky0123/vad-web
cp "$VAD/dist/vad.worklet.bundle.min.js" "$VAD/dist/silero_vad_v5.onnx" "$VAD/dist/silero_vad_legacy.onnx" "$OUT/vad/"
VORT="$VAD/node_modules/onnxruntime-web/dist"; [ -d "$VORT" ] || VORT=node_modules/onnxruntime-web/dist
cp "$VORT"/ort-wasm-simd-threaded*.wasm "$VORT"/ort-wasm-simd-threaded*.mjs "$OUT/vad/ort/"
if [ "${SPEECH_MODELS:-en}" = "none" ]; then
  echo '{"models": [], "files": []}' > "$OUT/manifest.json"; echo "speech models skipped"; exit 0
fi
LIST="$OUT/.files"; : > "$LIST"
grep -v '^#' speech-models.lock | grep -v '^\s*$' | while read -r repo rev path sha; do
  dest="$OUT/models/$repo/$path"; mkdir -p "$(dirname "$dest")"
  curl -fsSL "https://huggingface.co/$repo/resolve/$rev/$path" -o "$dest"
  got=$(sha256sum "$dest" 2>/dev/null | cut -d' ' -f1 || shasum -a 256 "$dest" | cut -d' ' -f1)
  [ "$got" = "$sha" ] || { echo "SHA-256 mismatch for $repo/$path" >&2; exit 1; }
  echo "$repo $path $(wc -c < "$dest" | tr -d ' ')" >> "$LIST"
  echo "ok $repo/$path"
done
repos=$(grep -v '^#' speech-models.lock | grep -v '^\s*$' | cut -d' ' -f1 | sort -u | sed 's/.*/"&"/' | paste -sd, -)
files=$(awk '{printf "%s{\"repo\": \"%s\", \"path\": \"%s\", \"bytes\": %s}", (NR>1?",":""), $1, $2, $3}' "$LIST")
rm -f "$LIST"
echo "{\"models\": [$repos], \"files\": [$files]}" > "$OUT/manifest.json"
