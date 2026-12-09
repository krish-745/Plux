"""Render single slides to PNG. python3 build/shot.py <deck html> <out dir> 7 8 A2 ...
Uses headless Chrome with ?only=N so each PNG is exactly one 1920x1080 slide (WebGL sky included)."""
import os, subprocess, sys
CH = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
html, out, ns = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
os.makedirs(out, exist_ok=True)
for n in ns:
    p = os.path.join(out, f's{n}.png')
    subprocess.run([CH, '--headless=new', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--hide-scrollbars',
                    '--window-size=1920,1080', '--virtual-time-budget=5000', '--run-all-compositor-stages-before-draw',
                    f'--screenshot={p}', f'file://{html}?only={n}'], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    print(p)
