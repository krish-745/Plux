"""Cut static Allo instances, each its own family, so PowerPoint/Keynote pick them up by name."""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
import os
SRC = os.path.expanduser('~/Library/Fonts/AlloVariable.ttf')
OUT = os.path.join(os.path.dirname(__file__), '..', 'fonts')
CUTS = {
    'Allo Deck Display': dict(opsz=32, wght=720, ROND=60),   # headlines
    'Allo Deck Hero':    dict(opsz=32, wght=800, ROND=75),   # giant numerals
    'Allo Deck Text':    dict(opsz=14, wght=420, ROND=40),   # body / spoken-support lines
    'Allo Deck Label':   dict(opsz=12, wght=640, ROND=60),   # captions, axis labels, kickers
}
for fam, loc in CUTS.items():
    f = instantiateVariableFont(TTFont(SRC), loc, updateFontNames=False)
    n = f['name']
    for rec in list(n.names):
        if rec.nameID in (16, 17, 21, 22, 25): n.removeNames(nameID=rec.nameID)
    ps = fam.replace(' ', '') + '-Regular'
    for nid, val in {1: fam, 2: 'Regular', 3: ps + ';plux-deck', 4: fam, 6: ps}.items():
        n.setName(val, nid, 3, 1, 0x409); n.setName(val, nid, 1, 0, 0)
    f['OS/2'].usWeightClass = 400; f['OS/2'].fsSelection = (f['OS/2'].fsSelection & ~0b1100001) | 0b1000000
    f['head'].macStyle = 0
    p = os.path.join(OUT, ps + '.ttf'); f.save(p); print(p)
