"""Convert TrueType static fonts to CFF (OTF) format required by static-to-variable.

The quadratic to cubic curve conversion is exact.

Usage:
    python ttf2otf.py in.ttf out.otf
"""
import sys
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen

src, dst = sys.argv[1:]
f = TTFont(src)
gs = f.getGlyphSet()
hmtx = f["hmtx"].metrics
charstrings = {}
for name in f.getGlyphOrder():
    pen = T2CharStringPen(hmtx[name][0], gs)
    gs[name].draw(pen)
    charstrings[name] = pen.getCharString()
ps = f["name"].getDebugName(6)
for t in ("glyf", "loca", "fpgm", "prep", "cvt ", "gasp", "hdmx", "LTSH", "VDMX"):
    if t in f:
        del f[t]
f.sfntVersion = "OTTO"
fb = FontBuilder(font=f, isTTF=False)
fb.setupCFF(ps, {"FullName": f["name"].getDebugName(4), "FamilyName": f["name"].getDebugName(1)}, charstrings, {})
fb.setupMaxp()
f["post"].formatType = 3.0
f.save(dst)
