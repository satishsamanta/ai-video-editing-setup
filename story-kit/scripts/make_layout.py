"""Write script/layout.json : stagings (plate + characters + props), and every line's action.

Scene coordinates are screen px of the 1920x1080 frame before the camera: a plate (1920x1280) is drawn from y=yOff,
a character stands with its feet at (x, y). Dialogue stagings use big characters with the feet just under the frame
(knee-up), wide stagings smaller full bodies.

What a layout can hold (Story.tsx / anim_data.py):
- Several stagings per scene ("s1a", "s1a@rev", ...). A line is cut into camera set-ups with
  `cuts: [{t: seconds from the line's start, sc: staging | still: {...}, cam, punch, ...}]`; gestures, walks and lip-sync
  keep the line's timing across its cuts.
- `still`: {img: est_*/insert_* (3:2 full frame, z0->z1 push, cx/cy 0-1, flicker)} or {img: cu_*, cu: True, x: 0-1 where
  the figure stands, flip, bg: blurred plate behind}. cu_* are static drawings: use them for reactions / short punches.
- `rise`: {who: [dy0, dy1, f0, f1]} (frames from the cut start) — someone rises from behind the well (fg layer).
- `cam.spk`: frame a listener like a speaker (frameAround keeps the others fully in or out).
- Held lantern: `hang: True` holds turn about the handle; one hold for the front rig (handF) and one for the
  side rig (handN), so the lantern stays in the hand while walking.
The stagings live in script modules scripts/stage/partN.py (S = stagings, A = line actions, SFX = extra sounds;
helpers in scripts/stage/common.py), so several sessions can stage different parts at the same time. This script
merges every part (a key defined twice = error).
  python scripts/make_layout.py [--out <layout.json>]   (default script/layout.json)
"""
import importlib
import json
import sys
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
PUB = PROJ / "anim" / "public"
sys.path.insert(0, str(Path(__file__).resolve().parent))

S, A = {}, {}
for f in sorted((Path(__file__).parent / "stage").glob("part*.py"), key=lambda p: int(p.stem[4:])):
    n = f.stem[4:]
    mod = importlib.import_module(f"stage.{f.stem}")
    for name, src, dst in (("staging", mod.S, S), ("line", mod.A, A)):
        dup = set(src) & set(dst)
        if dup:
            raise SystemExit(f"part{n}: {name} defined twice: {sorted(dup)}")
        dst.update(src)
OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else PROJ / "script" / "layout.json"

# gestures: use the pose sprite of that name when the rig has one; names without a sprite are arm gestures
SPRITES = {}
for d in (PUB / "rigs").iterdir():
    rj = d / "rig.json"
    if rj.exists() and not d.name.startswith("side_"):
        SPRITES[d.name] = set(json.loads(rj.read_text(encoding="utf-8")).get("poses", {}))

stills, cus = {"title_art"}, set()
for act in A.values():
    for c in act.get("cuts", []):
        st = c.get("still")
        if st:
            (cus if st.get("cu") else stills).add(st["img"])
plates = {s["plate"] for s in S.values()} | {c["still"]["bg"] for a in A.values() for c in a.get("cuts", [])
                                              if c.get("still", {}).get("bg")}
props = sorted({p["name"] for s in S.values() for p in s.get("props", [])}
               | {p["name"] for a in A.values() for c in a.get("cuts", []) for p in c.get("props", []) + c.get("fly", [])}
               | {h["src"].split("/")[-1].removesuffix(".png") for s in list(S.values()) + list(A.values())
                  for hs in s.get("holds", {}).values() for h in hs})
L = {"plates": sorted(plates), "props": props, "stills": sorted(stills), "cus": sorted(cus), "scenes": S, "actions": A}
OUT.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
print("stagings:", len(S), "lines:", len(A), "cuts:", sum(len(a.get("cuts", [])) for a in A.values()),
      "stills:", len(stills), "cu:", len(cus), "props:", props)
