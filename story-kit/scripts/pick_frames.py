"""Write anim/src/pick.json: frames to check, given as <shot>@<fraction> (e.g. s4b_0@0.5). Prints frame numbers."""
import json, sys
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
shots = {s["key"]: s for s in json.loads((PROJ / "anim/src/data.json").read_text(encoding="utf-8"))["shots"]}
out = []
for arg in sys.argv[1:]:
    key, q = arg.split("@")
    s = shots[key]
    out.append(int(s["f0"] + (s["f1"] - s["f0"] - 1) * float(q)))
(PROJ / "anim/src/pick.json").write_text(json.dumps(out))
print(out)
