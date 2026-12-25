"""Shared helpers for the per-part staging modules (scripts/stage/partN.py). See make_layout.py for the format."""


def C(who, x, f, y=1170, z=10, **kw):
    return {"who": who, "x": x, "y": y, "facing": f, "z": z, **kw}


def P(name, x, y, w, z=20, **kw):
    return {"name": name, "x": x, "y": y, "w": w, "z": z, **kw}


def ST(img, z0=1.0, z1=1.12, cx=0.5, cy=0.5, **kw):
    return {"img": img, "z0": z0, "z1": z1, "cx": cx, "cy": cy, **kw}


def CU(img, x=0.5, z0=1.0, z1=1.1, cx=None, cy=0.38, **kw):
    return {"img": img, "cu": True, "x": x, "z0": z0, "z1": z1, "cx": x if cx is None else cx, "cy": cy, **kw}


def cut(t, **kw):
    return {"t": t, **kw}


DLG = 860
NIGHT = {"tint": "night"}
OFF = 6000  # x of a character who is not there yet / any more
# A held prop is attached to a part of the rig, at the handle in rig px, e.g.
# {"part": "handF", "src": "props/prop_lantern.png", "x": 228, "y": 1072, "w": 150, "hang": True, "z": 70}
