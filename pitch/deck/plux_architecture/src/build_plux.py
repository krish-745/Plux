"""Assemble ../plux-architecture.svg and ../index.html (run from this folder): overview + one sheet per section, switched by :target."""
import os
import sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from plux_lib import Sheet
import plux_sheets as ps
import plux_overview as po

font = open("inter_fontface.txt", encoding="utf-8").read()
style = ("@font-face{font-family:'Inter';font-weight:100 900;src:url(" + font + ") format('woff2')}"
         "svg{font-family:Inter,system-ui,sans-serif}.sheet{display:none}.sheet:target,.overview{display:inline}"
         ".sheet:target ~ .overview{display:none}.jump{cursor:pointer}.jump:hover>rect:first-of-type{stroke-width:2.6}")
parts = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="100%" height="100%">',
         "<title>Plux Architecture</title>", f"<style>{style}</style>"]
only = sys.argv[1] if len(sys.argv) > 1 else None
for i, (sid, title, short, icon, fn) in enumerate(ps.SHEETS, start=1):
    S = Sheet()
    fn(S, i)
    parts.append(f'<g id="{sid}" class="sheet"><svg viewBox="0 0 1920 1080" width="100%" height="100%">'
                 '<rect width="1920" height="1080" fill="#FFFFFF"/>' + S.svg() + "</svg></g>")
parts.append(po.index_sheet(ps.SHEETS))
parts.append(po.overview(ps.SHEETS))
parts.append("</svg>")
out = "../plux-architecture.svg"
open(out, "w", encoding="utf-8").write("\n".join(parts))
print(out, len(ps.SHEETS), "sheets")
svg_body = "\n".join(parts)
html = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        "<title>Plux Architecture</title><style>html,body{margin:0;height:100%;background:#FFFFFF;overflow:hidden}"
        "body>svg{display:block;width:100vw;height:100vh}</style></head><body>" + svg_body + open("review_layer.html", encoding="utf-8").read() + "</body></html>")
outh = "../index.html"
open(outh, "w", encoding="utf-8").write(html)
print(outh)
