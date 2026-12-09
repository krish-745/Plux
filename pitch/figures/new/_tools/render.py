"""Render every SVG in one figure folder to PNG with headless Chrome, for a visual check.
Usage: python -I render.py <figure-folder> <scratch-out-folder>
PNGs go to the scratch folder (never commit them)."""
import subprocess, sys
from pathlib import Path

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
src, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
for svg in sorted(src.glob("*.svg")):
    png = out / (svg.stem + ".png")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--window-size=1920,1080", f"--screenshot={png}", svg.as_uri()],
                   capture_output=True, timeout=60)
    print(png if png.exists() else f"FAILED {svg.name}")
