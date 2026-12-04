#!/usr/bin/env sh
# Build-time only (Part 5 v3, v4): put every speech asset under public/speech/, from our lock files, so the running app
# loads nothing from any other host.
#   public/speech/models/<repo>/...   Moonshine and Whisper Hinglish (speech in), Kokoro (speech out), checked by SHA-256 against speech-models.lock
#   public/speech/ort/                onnxruntime-web WASM for Transformers.js (its default is a CDN); not in lean, which
#                                     has no Transformers.js model (Whisper, Moonshine and the browser voices are out)
#   public/speech/ort-parakeet/       parakeet.js's own onnxruntime-web (a newer version; its default is also a CDN)
#   public/speech/vad/                the voice-activity worklet and Silero v5 model (MIT), and its own runtime in ort/:
#                                     only the plain WASM build, the one MicVAD's onnxruntime-web/wasm import loads
#   public/speech/manifest.json       what was fetched; the client offers speech only if its models are listed, and
#                                     Admin > System shows each file's size for its download progress
# SPEECH_MODELS picks which lock rows go in the image (the 5 GB limit, PS section 5):
#   lean  Parakeet only (speech in), about 0.66 GB: the default since 3 Dec, when the voice moved to the tts container
#         (§5.20). With the tts container down, the voice is captions only.
#   lean-kokoro  Parakeet and Kokoro fp32 with af_heart, about 0.99 GB: the browser voice as a fallback (§5.19)
#   lean-supertonic  Parakeet and Supertonic 3, about 1.06 GB: the same, with Supertonic as the browser voice
#   all   every row, for comparing models in the speech playground (Admin > Speech); about 2.1 GB
#   en    the old name for all
#   none  no models (the manifest then lists none, and no speech control renders)
set -eu
cd "$(dirname "$0")/.."
OUT=public/speech
SET="${SPEECH_MODELS:-lean}"
rm -rf "$OUT" && mkdir -p "$OUT/models" "$OUT/ort-parakeet" "$OUT/vad/ort"
if [ "$SET" != "lean" ] && [ "$SET" != "none" ]; then  # Transformers.js models need its runtime; lean has none
  mkdir -p "$OUT/ort"
  cp node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.jsep.wasm node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.jsep.mjs "$OUT/ort/"
fi
PORT_=node_modules/parakeet.js/node_modules/onnxruntime-web/dist; [ -d "$PORT_" ] || PORT_=node_modules/onnxruntime-web/dist
cp "$PORT_"/ort-wasm-simd-threaded.jsep.wasm "$PORT_"/ort-wasm-simd-threaded.jsep.mjs "$OUT/ort-parakeet/"  # its default bundle loads the jsep build
VAD=node_modules/@ricky0123/vad-web
cp "$VAD/dist/vad.worklet.bundle.min.js" "$VAD/dist/silero_vad_v5.onnx" "$OUT/vad/"  # vad.ts asks for model v5
VORT="$VAD/node_modules/onnxruntime-web/dist"; [ -d "$VORT" ] || VORT=node_modules/onnxruntime-web/dist
cp "$VORT"/ort-wasm-simd-threaded.wasm "$VORT"/ort-wasm-simd-threaded.mjs "$OUT/vad/ort/"  # not jsep, jspi or asyncify
if [ "$SET" = "none" ]; then
  echo '{"models": [], "files": []}' > "$OUT/manifest.json"; echo "speech models skipped"; exit 0
fi
case "$SET" in lean|lean-kokoro|lean-supertonic|all|en) ;; *) echo "SPEECH_MODELS must be lean, lean-kokoro, lean-supertonic, all, en or none (got $SET)" >&2; exit 1 ;; esac
ROWS="$OUT/.rows"
# lean keeps Parakeet; lean-kokoro adds Kokoro's fp32 build; lean-supertonic adds Supertonic; Whisper and Moonshine stay out
grep -v '^#' speech-models.lock | grep -v '^\s*$' | awk -v set="$SET" \
  '(set !~ /^lean/) || $1 ~ /^ysdede\/parakeet-/ \
   || (set == "lean-kokoro" && $1 ~ /^onnx-community\/Kokoro-/ && $3 != "onnx/model_quantized.onnx") \
   || (set == "lean-supertonic" && $1 ~ /^Supertone\/supertonic-/)' > "$ROWS"
LIST="$OUT/.files"; : > "$LIST"
while read -r repo rev path sha; do
  dest="$OUT/models/$repo/$path"; mkdir -p "$(dirname "$dest")"
  curl -fsSL "https://huggingface.co/$repo/resolve/$rev/$path" -o "$dest"
  got=$(sha256sum "$dest" 2>/dev/null | cut -d' ' -f1 || shasum -a 256 "$dest" | cut -d' ' -f1)
  [ "$got" = "$sha" ] || { echo "SHA-256 mismatch for $repo/$path" >&2; exit 1; }
  echo "$repo $path $(wc -c < "$dest" | tr -d ' ')" >> "$LIST"
  echo "ok $repo/$path"
done < "$ROWS"
repos=$(cut -d' ' -f1 "$ROWS" | sort -u | sed 's/.*/"&"/' | paste -sd, -)
files=$(awk '{printf "%s{\"repo\": \"%s\", \"path\": \"%s\", \"bytes\": %s}", (NR>1?",":""), $1, $2, $3}' "$LIST")
rm -f "$LIST" "$ROWS"
echo "{\"models\": [$repos], \"files\": [$files]}" > "$OUT/manifest.json"
