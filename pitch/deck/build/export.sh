#!/bin/zsh
# deck.html → Plux_5709.pdf (one 1920×1080 page per slide). Needs Chrome or Chromium, plus poppler (pdfinfo).
cd "$(dirname $0)/.."
for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "/Applications/Chromium.app/Contents/MacOS/Chromium" "$(command -v google-chrome)" "$(command -v chromium)" "$(command -v chromium-browser)" \
         "/c/Program Files/Google/Chrome/Application/chrome.exe" "/c/Program Files (x86)/Google/Chrome/Application/chrome.exe" "$(command -v chrome)"; do
  [[ -n "$c" && -x "$c" ]] && CHROME="$c" && break
done
[[ -z "$CHROME" ]] && { echo "Chrome/Chromium not found"; exit 1; }
# Windows (Git Bash): Chrome needs C:/... paths, not /c/...
HERE="$PWD"; command -v cygpath >/dev/null && HERE="$(cygpath -m "$PWD")"
URL="file://$HERE/deck.html"; [[ "$HERE" == [A-Za-z]:* ]] && URL="file:///$HERE/deck.html"
"$CHROME" --headless=new --use-angle=swiftshader --enable-unsafe-swiftshader --no-pdf-header-footer \
  --virtual-time-budget=8000 --run-all-compositor-stages-before-draw \
  --print-to-pdf="$HERE/Plux_5709.pdf" "$URL" 2>/dev/null
pdfinfo Plux_5709.pdf | grep -E "Pages|Page size"
# Shrink for sharing (GitHub caps files at 100 MB): images to 160 dpi JPEG q88, text and vectors untouched.
if command -v gs >/dev/null; then
  gs -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=pdfwrite -dCompatibilityLevel=1.6 -dDownsampleColorImages=true -dColorImageResolution=160 \
    -dColorImageDownsampleType=/Bicubic -dAutoFilterColorImages=false -dColorImageFilter=/DCTEncode -dJPEGQ=88 \
    -dDownsampleGrayImages=true -dGrayImageResolution=160 -sOutputFile=Plux_5709.small.pdf Plux_5709.pdf && mv Plux_5709.small.pdf Plux_5709.pdf
fi
ls -lh Plux_5709.pdf | awk '{print "size", $5}'
