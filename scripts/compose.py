"""Rebuild ǿ in the variable font as ø plus the acute of ó, both already interpolating.
Restores OFL copyright and license metadata dropped during the build.

Usage:
    python compose.py in.ttf out.ttf [master_weights]
"""
import sys
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.varLib.models import VariationModel, normalizeLocation, piecewiseLinearMap

src, dst = sys.argv[1:3]
MASTERS = tuple(int(w) for w in (sys.argv[3] if len(sys.argv) > 3 else "200,400,600,700,900").split(","))
vf = TTFont(src)
axis = vf["fvar"].axes[0]


def normalized(wght):
    loc = normalizeLocation({"wght": wght}, {"wght": (axis.minValue, axis.defaultValue, axis.maxValue)})
    if "avar" in vf:
        loc["wght"] = piecewiseLinearMap(loc["wght"], vf["avar"].segments["wght"])
    return loc


def points(glyf, name):
    g = glyf[name]
    coords, ends, flags = g.getCoordinates(glyf)
    return list(coords), list(ends), list(flags)


def compose(font):
    glyf, hmtx = font["glyf"], font["hmtx"]
    coords, ends, flags = points(glyf, "oslash")
    ocoords, oends, oflags = points(glyf, "oacute")
    starts = [0] + [e + 1 for e in oends[:-1]]
    # the acute is the contour that sits highest
    i = max(range(len(oends)), key=lambda c: min(y for _, y in ocoords[starts[c]:oends[c] + 1]))
    dx = (hmtx["oslash"][0] - hmtx["o"][0]) / 2
    acute = [(x + dx, y) for x, y in ocoords[starts[i]:oends[i] + 1]]
    ends = ends + [len(coords) + len(acute) - 1]
    return coords + acute, ends, flags + oflags[starts[i]:oends[i] + 1], hmtx["oslash"][0]


samples = {}
for w in MASTERS:
    inst = instantiateVariableFont(TTFont(src), {"wght": w})
    samples[w] = compose(inst)

base_coords, ends, flags, base_adv = samples[axis.defaultValue]
assert all(len(s[0]) == len(base_coords) for s in samples.values())

glyph = Glyph()
glyph.numberOfContours = len(ends)
glyph.coordinates = GlyphCoordinates([(round(x), round(y)) for x, y in base_coords])
glyph.endPtsOfContours = ends
glyph.flags = bytearray(f & 1 for f in flags)
glyph.program = vf["glyf"]["oacute"].program
vf["glyf"]["oslashacute"] = glyph
glyph.recalcBounds(vf["glyf"])
vf["hmtx"]["oslashacute"] = (base_adv, glyph.xMin)

# Per-master points plus four phantom points (only horizontal advance moves)
masters = [GlyphCoordinates([(round(x), round(y)) for x, y in samples[w][0]] + [(0, 0), (samples[w][3], 0), (0, 0), (0, 0)])
           for w in MASTERS]
model = VariationModel([normalized(w) for w in MASTERS], axisOrder=["wght"])
variations = []
for deltas, support in zip(model.getDeltas(masters), model.supports):
    if not support:
        continue  # the default master
    if any(d != (0, 0) for d in deltas):
        variations.append(TupleVariation(support, [(round(x), round(y)) for x, y in deltas]))
vf["gvar"].variations["oslashacute"] = variations

# Restore OFL copyright and license records dropped by the build
vf["name"].setName("Copyright (c) 2009-2011 by Accademia di Belle Arti di Urbino and students of MA course of "
                   "Visual design. Some rights reserved.", 0, 3, 1, 0x409)
vf["name"].setName("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
                   "This license is available with a FAQ at: https://openfontlicense.org", 13, 3, 1, 0x409)
vf["name"].setName("https://openfontlicense.org", 14, 3, 1, 0x409)
vf.save(dst)
print("oslashacute:", len(base_coords), "points,", len(variations), "variation tuples")
