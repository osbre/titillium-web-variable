"""Repair glyphs broken in upstream Titillium Web statics for clean master interpolation.

Usage:
    python prep.py <sources_otf_dir> <output_fixed_dir>
"""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen

WEIGHTS = {"ExtraLight": 200, "Light": 300, "Regular": 400, "SemiBold": 600, "Bold": 700, "Black": 900}
src, dst = sys.argv[1:]
fonts = {w: TTFont(f"{src}/TitilliumWeb-{w}.otf") for w in WEIGHTS}


def contours(font, glyph):
    rec = RecordingPen()
    font.getGlyphSet()[glyph].draw(rec)
    out, cur = [], []
    for op, args in rec.value:
        cur.append((op, args))
        if op in ("closePath", "endPath"):
            out.append(cur)
            cur = []
    return out


def points(contour):
    return [p for _, args in contour for p in args]


def bounds(cs):
    pts = [p for c in cs for p in points(c)]
    return min(x for x, _ in pts), min(y for _, y in pts), max(x for x, _ in pts), max(y for _, y in pts)


def shift(contour, dx, dy=0):
    return [(op, [(x + dx, y + dy) for x, y in args]) for op, args in contour]


def lerp(a, b, t):
    return [(op, [(xa + (xb - xa) * t, ya + (yb - ya) * t) for (xa, ya), (xb, yb) in zip(aa, ba)])
            for (op, aa), (_, ba) in zip(a, b)]


def put(font, glyph, cs, advance=None):
    cff = font["CFF "].cff
    top = cff.topDictIndex[0]
    advance = font["hmtx"][glyph][0] if advance is None else advance
    pen = T2CharStringPen(advance, None)
    for c in cs:
        for op, args in c:
            getattr(pen, op)(*[(round(x), round(y)) for x, y in args])
    cs_old = top.CharStrings[glyph]
    top.CharStrings[glyph] = pen.getCharString(private=cs_old.private, globalSubrs=cs_old.globalSubrs)
    font["hmtx"][glyph] = (advance, round(bounds(cs)[0]) if cs else 0)


for w, f in fonts.items():
    # ‚ is a tiny stray mark in Light/Regular/SemiBold: use the left mark of this weight's „ instead
    left = min(contours(f, "quotedblbase"), key=lambda c: bounds([c])[0])
    comma_lsb = bounds(contours(f, "comma"))[0]
    put(f, "quotesinglbase", [shift(left, comma_lsb - bounds([left])[0])], f["hmtx"]["comma"][0])

    # Ţ is empty (advance 0) in every weight but Black, where the cedilla is merged into the T:
    # T plus this weight's cedilla, its stem centred under the T's stem
    t = contours(f, "T")
    ced = contours(f, "cedilla")
    stem = [x for x, y in points(ced[0]) if y > -5]
    tx0, _, tx1, _ = bounds(t)
    put(f, "Tcedilla", t + [shift(c, (tx0 + tx1) / 2 - (min(stem) + max(stem)) / 2) for c in ced], f["hmtx"]["T"][0])


# ǿ: the reconstruction can't match ø's contours and the acute together, so every weight gets Regular's
# ǿ as a placeholder; compose.py rebuilds it in the variable font from ø + the acute of ó
placeholder = contours(fonts["Regular"], "oslashacute")
for f in fonts.values():
    put(f, "oslashacute", placeholder, f["hmtx"]["oslash"][0])

# Black's spacing accents sit off-centre on 400-833 unit advances (the others use ~268):
# give them Bold's advance and Bold's horizontal centring
ACCENTS = ["grave", "acute", "circumflex", "caron", "tilde", "dieresis", "macron", "breve", "ring",
           "hungarumlaut", "cedilla", "ogonek"]
black, bold = fonts["Black"], fonts["Bold"]
for g in ACCENTS + [a + ".cap" for a in ACCENTS if a + ".cap" in bold.getGlyphOrder()]:
    cs = contours(black, g)
    x0, _, x1, _ = bounds(cs)
    bx0, _, bx1, _ = bounds(contours(bold, g))
    put(black, g, [shift(c, (bx0 + bx1) / 2 - (x0 + x1) / 2) for c in cs], bold["hmtx"][g][0])

# Black's ¾ has a 1650 advance for a 922 wide drawing: give it ¼'s right side bearing
rsb = black["hmtx"]["onequarter"][0] - bounds(contours(black, "onequarter"))[2]
put(black, "threequarters", contours(black, "threequarters"), round(bounds(contours(black, "threequarters"))[2] + rsb))

# ◊ is a small squashed diamond in Light/Regular/SemiBold: interpolate ExtraLight and Bold's full-size one
lo, hi = contours(fonts["ExtraLight"], "lozenge"), contours(fonts["Bold"], "lozenge")
for w in ("Light", "Regular", "SemiBold"):
    t = (WEIGHTS[w] - 200) / (700 - 200)
    put(fonts[w], "lozenge", [lerp(a, b, t) for a, b in zip(lo, hi)])

# ÷ in Light/Regular/SemiBold has the bar fused with a dot or a misshapen dot: interpolate the three
# rectangles of ExtraLight and Bold (top to bottom), each drawn with Bold's corner order
lo = sorted(contours(fonts["ExtraLight"], "divide"), key=lambda c: -bounds([c])[1])
hi = sorted(contours(fonts["Bold"], "divide"), key=lambda c: -bounds([c])[1])
for w in ("Light", "Regular", "SemiBold"):
    t = (WEIGHTS[w] - 200) / (700 - 200)
    rects = []
    for a, b in zip(lo, hi):
        box = [p + (q - p) * t for p, q in zip(bounds([a]), bounds([b]))]
        bx0, by0, bx1, by1 = bounds([b])
        rects.append([(op, [(box[0] if x == bx0 else box[2], box[1] if y == by0 else box[3]) for x, y in args])
                      for op, args in b])
    put(fonts[w], "divide", rects)

for w, f in fonts.items():
    f.save(f"{dst}/TitilliumWeb-{w}.otf")
    print("wrote", w)
