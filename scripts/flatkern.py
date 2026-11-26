"""Drop GPOS variations: kerning and mark positions are fixed at values for a designated weight.

Usage:
    python flatkern.py in.ttf out.ttf [wght]
"""
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib.models import normalizeLocation, piecewiseLinearMap
from fontTools.varLib.varStore import VarStoreInstancer

# device table -> the value it varies
DEVICES = {"XPlaDevice": "XPlacement", "YPlaDevice": "YPlacement", "XAdvDevice": "XAdvance",
           "YAdvDevice": "YAdvance", "XDeviceTable": "XCoordinate", "YDeviceTable": "YCoordinate"}
FORMATS = ("ValueFormat", "ValueFormat1", "ValueFormat2")


def bake(obj, deltas, seen):
    if id(obj) in seen or not hasattr(obj, "__dict__"):
        return
    seen.add(id(obj))
    for device, field in DEVICES.items():
        dev = getattr(obj, device, None)
        if dev is not None:
            if dev.DeltaFormat == 0x8000:
                setattr(obj, field, getattr(obj, field, 0) + round(deltas[(dev.StartSize << 16) | dev.EndSize]))
            delattr(obj, device)
    if type(obj).__name__ == "Anchor" and getattr(obj, "Format", 1) == 3:
        obj.Format = 1
    for name in FORMATS:
        if isinstance(getattr(obj, name, None), int):
            setattr(obj, name, getattr(obj, name) & 0x000F)  # placement/advance only, no device tables
    for v in vars(obj).values():
        for item in v if isinstance(v, list) else v.values() if isinstance(v, dict) else [v]:
            bake(item, deltas, seen)


src, dst = sys.argv[1:3]
f = TTFont(src)
axis = f["fvar"].axes[0]
wght = float(sys.argv[3]) if len(sys.argv) > 3 else axis.defaultValue
loc = normalizeLocation({"wght": wght}, {"wght": (axis.minValue, axis.defaultValue, axis.maxValue)})
if "avar" in f:
    loc["wght"] = piecewiseLinearMap(loc["wght"], f["avar"].segments["wght"])
gpos, gdef = f["GPOS"].table, f["GDEF"].table
gpos.ensureDecompiled(recurse=True)
bake(gpos, VarStoreInstancer(gdef.VarStore, f["fvar"].axes, loc), set())
gdef.VarStore = None
gdef.Version = 0x00010002
f.save(dst)
