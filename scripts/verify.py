"""Compare the variable font at each named weight against upstream statics.

Usage:
    python verify.py <variable_font.ttf> <statics_dir>
"""
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.areaPen import AreaPen

WEIGHTS = {"ExtraLight": 200, "Light": 300, "Regular": 400, "SemiBold": 600, "Bold": 700, "Black": 900}
# repaired by prep.py, or not in every static; commaaccent (U+F6C3) comes out zero-width from the build
REPAIRED = {".notdef", "quotesinglbase", "divide", "Tcedilla", "lozenge", "oslashacute", "threequarters", "commaaccent", "DLE", "ogonek.cap"}
ACCENTS = {"grave", "acute", "circumflex", "caron", "tilde", "dieresis", "macron", "breve", "ring",
           "hungarumlaut", "cedilla", "ogonek"}
vf, statics = sys.argv[1:]
fvar = TTFont(vf)["fvar"]
print("fvar", [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in fvar.axes],
      [TTFont(vf)["name"].getDebugName(i.subfamilyNameID) for i in fvar.instances])


def measure(gs, g):
    b, a = BoundsPen(gs), AreaPen(gs)
    gs[g].draw(b)
    gs[g].draw(a)
    return b.bounds, abs(a.value)


for name, wght in WEIGHTS.items():
    if not fvar.axes[0].minValue <= wght <= fvar.axes[0].maxValue:
        continue
    inst = instantiateVariableFont(TTFont(vf), {"wght": wght})
    ref = TTFont(f"{statics}/TitilliumWeb-{name}.ttf")
    igs, rgs = inst.getGlyphSet(), ref.getGlyphSet()
    rows = []
    for g in ref.getGlyphOrder():
        if g in REPAIRED or g not in igs or (name == "Black" and g.split(".")[0] in ACCENTS):
            continue
        (ib, ia), (rb, ra) = measure(igs, g), measure(rgs, g)
        adv = abs(inst["hmtx"][g][0] - ref["hmtx"][g][0])
        box = max(abs(x - y) for x, y in zip(ib, rb)) if ib and rb else 0
        ink = abs(ia - ra) / ra if ra else 0
        rows.append((box, adv, ink, g))
    rows.sort(reverse=True)
    worst_ink = max(rows, key=lambda r: r[2])
    print(f"{wght} {name:10} glyphs {len(rows)}  max advance diff {max(r[1] for r in rows)}  "
          f"max bbox diff {rows[0][0]:.0f} ({rows[0][3]})  max ink diff {worst_ink[2]:.1%} ({worst_ink[3]})  "
          f"bbox>10: {sum(r[0] > 10 for r in rows)}")
    for box, adv, ink, g in rows[:5]:
        if box > 10:
            print(f"     {g:16} bbox {box:.0f}  adv {adv}  ink {ink:.1%}")
