"""Turn an image into a small data URI for <image href="..."> inside an SVG (so it shows even when the SVG is loaded via <img>).
Import:  from embed import uri;  uri(path, width=600)  -> 'data:image/webp;base64,...'
Keep each embedded image under ~120 KB: pass the width the tile actually needs."""
import base64, io
from PIL import Image

def uri(path, width=600, quality=72):
    im = Image.open(path).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=quality)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()

def svg_uri(path):
    """Inline a small icon SVG (e.g. a tool logo) as a data URI."""
    return "data:image/svg+xml;base64," + base64.b64encode(open(path, "rb").read()).decode()
