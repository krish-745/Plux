#!/bin/zsh
# deck.html → Plux_5709.pdf (one 1920×1080 page per slide). Needs Chrome or Chromium, plus poppler (pdfinfo).
cd "$(dirname $0)/.."
for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "/Applications/Chromium.app/Contents/MacOS/Chromium" "$(command -v google-chrome)" "$(command -v chromium)" "$(command -v chromium-browser)"; do
  [[ -n "$c" && -x "$c" ]] && CHROME="$c" && break
done
[[ -z "$CHROME" ]] && { echo "Chrome/Chromium not found"; exit 1; }
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer \
  --virtual-time-budget=8000 --run-all-compositor-stages-before-draw \
  --print-to-pdf="$PWD/Plux_5709.pdf" "file://$PWD/deck.html" 2>/dev/null
pdfinfo Plux_5709.pdf | grep -E "Pages|Page size"
