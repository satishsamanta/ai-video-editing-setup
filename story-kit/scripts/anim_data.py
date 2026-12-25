"""Build anim/src/data.json for the Remotion puppet render, and copy assets into anim/public.

Reads edit/timeline.json (same timing as the audio mix), script/layout.json (scene staging),
anim/public/rigs/*/rig.json and voice/*.mp3 (for lip-sync levels).
"""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from rig_cut import read_png, write_png, remove_bg  # noqa: E402

PROJ = Path(__file__).resolve().parents[1]
ANIM = PROJ / "anim"
PUB = ANIM / "public"
FPS = 25

# height of each character compared with a normal adult, e.g. {"boy": 0.85}: "heights" in story.json
HEIGHTS = json.loads((PROJ / "script" / "story.json").read_text(encoding="utf-8")).get("heights", {})


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def levels(mp3, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    hop = 16000 // FPS
    out = []
    for i in range(n):
        seg = x[i * hop:(i + 1) * hop]
        out.append(float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0)
    a = np.array(out)
    ref = np.percentile(a[a > 0.005], 90) if (a > 0.005).any() else 1
    return [round(float(v), 3) for v in np.clip(a / ref, 0, 1.2)]


def prep_assets(layout):
    (PUB / "plates").mkdir(parents=True, exist_ok=True)
    (PUB / "props").mkdir(parents=True, exist_ok=True)
    (PUB / "stills").mkdir(parents=True, exist_ok=True)
    src = ANIM / "src_images"
    for name in layout["plates"]:
        dst = PUB / "plates" / f"{name}.jpg"
        if not dst.exists():
            ff("-i", src / f"{name}.png", "-vf", "scale=1920:1280:flags=lanczos", "-q:v", "2", dst)
    props = {}
    for name in layout["props"]:
        dst = PUB / "props" / f"{name}.png"
        if not dst.exists():
            img = remove_bg(read_png(src / f"{name}.png"))
            a = img[..., 3] > 8
            ys, xs = np.nonzero(a)
            write_png(dst, img[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(dst)],
                           capture_output=True, text=True)
        w, h = map(int, r.stdout.strip().split(","))
        props[name] = {"src": f"props/{name}.png", "w": w, "h": h}
    for sid in layout["stills"]:  # est_* / insert_* / title_art (3:2) from src_images
        dst = PUB / "stills" / f"{sid}.jpg"
        if not dst.exists():
            ff("-i", src / f"{sid}.png", "-vf", "scale=1920:1280:flags=lanczos", "-q:v", "2", dst)
    (PUB / "cu").mkdir(parents=True, exist_ok=True)
    for cid in layout.get("cus", []):  # cu_* close-up heads: white removed, full canvas kept
        dst = PUB / "cu" / f"{cid}.png"
        if not dst.exists():
            write_png(dst, remove_bg(read_png(src / f"{cid}.png")))
    return props


def main():
    # env TIMELINE / LAYOUT / DATA_OUT: read/write other files (stage_check.py uses a private copy per session)
    tl = json.loads(Path(os.environ.get("TIMELINE", PROJ / "edit" / "timeline.json")).read_text(encoding="utf-8"))
    layout = json.loads(Path(os.environ.get("LAYOUT", PROJ / "script" / "layout.json")).read_text(encoding="utf-8"))
    props = prep_assets(layout)
    rigs = {}
    for d in (PUB / "rigs").iterdir():
        if (d / "rig.json").exists():
            r = json.loads((d / "rig.json").read_text(encoding="utf-8"))
            r["height"] = HEIGHTS.get(r["name"].replace("side_", ""), 1.0)
            rigs[r["name"]] = r
    title_f0 = round(tl["title_start"] * FPS)
    title_f1 = round((tl["title_start"] + tl["title_dur"]) * FPS)
    title = {"key": "title", "scene": "s0", "f0": title_f0, "f1": title_f1, "who": "narrator", "focus": "wide",
             "fadeIn": [0.45, "black"], "fadeOut": [0.18, "white"], "idx": 0, "text": "",
             "act": {"still": {"img": "title_art", "title": True, "z0": 1.0, "z1": 1.07, "cx": 0.5, "cy": 0.5},
                     **layout.get("actions", {}).get("title", {})}}
    shots = []
    secs = tl["sections"]
    for s in tl["shots"]:
        f0 = round(s["start"] * FPS); f1 = round((s["start"] + s["dur"]) * FPS)
        fi = fo = None
        if s["first_in_section"]: fi = [0.35, "white"]
        elif s["first_in_scene"]: fi = [0.12, "white"]
        if s["last_in_section"] and s["section"] != secs[-1]["id"]: fo = [0.2, "white"]
        elif s["last_in_section"]: fo = [1.0, "black"]
        elif s["last_in_scene"]: fo = [0.08, "white"]
        if f0 == 0: fi = None                                 # cold open: straight onto the night village (no black first frame)
        if f1 == title_f0: fo = [0.45, "black"]               # into the title card
        if s is tl["shots"][-1]: fo = [1.2, "black"]          # end of the timeline (preview or film)
        if f0 == title_f1: fi = [0.25, "white"]
        act = dict(layout.get("actions", {}).get(s["key"], {}))
        cuts = []
        for i, c in enumerate(act.pop("cuts", [])):
            c = dict(c); t0 = c.pop("t")
            a = f0 + round(t0 * FPS)
            cuts.append({"f0": a, "key": f"{s['key']}#{i}", "idx": (s["idx"] + 1) * 10 + i, "punch": c.pop("punch", False), "act": c})
        for i, c in enumerate(cuts):
            c["f1"] = cuts[i + 1]["f0"] if i + 1 < len(cuts) else f1
        if cuts and cuts[0]["f0"] > f0:
            raise SystemExit(f"{s['key']}: the first cut must start at t=0")
        if f0 == title_f1:
            shots.append(title)
        shots.append({"key": s["key"], "scene": s["scene"], "section": s["section"], "f0": f0, "f1": f1,
                      "who": s["who"], "focus": s["focus"], "punch": s["punch"], "idx": s["idx"] + 1,
                      "text": s["text"], "fadeIn": fi, "fadeOut": fo, "act": act, **({"cuts": cuts} if cuts else {})})
    if tl.get("outro_start") is not None:  # moral card + end card after the last line (anim/src/Outro.tsx)
        moral = json.loads((PROJ / "script" / "story.json").read_text(encoding="utf-8"))["moral_card"]
        shots.append({"key": "outro", "scene": "s0", "f0": round(tl["outro_start"] * FPS), "f1": round(tl["total"] * FPS),
                      "who": "narrator", "focus": "wide", "idx": 0, "text": "",
                      "act": {"outro": {"moral": moral, "moralLen": round(tl["moral_dur"] * FPS)}}})
    voices = []
    for v in tl["voices"]:
        f0 = round(v["start"] * FPS)
        n = int(v["dur"] * FPS) + 2
        voices.append({"who": v["who"], "key": v["key"], "f0": f0, "lv": levels(PROJ / "voice" / v["file"], n)})
    story = json.loads((PROJ / "script" / "story.json").read_text(encoding="utf-8"))
    data = {"fps": FPS, "duration": shots[-1]["f1"], "title": story["title"], "tagline": story["tagline"], "rigs": rigs, "props": props,
            "plates": layout["plates"], "scenes": layout["scenes"], "shots": shots, "voices": voices,
            "sections": [{"id": s["id"], "f0": round(s["start"] * FPS), "f1": round(s["end"] * FPS)} for s in secs]}
    Path(os.environ.get("DATA_OUT", ANIM / "src" / "data.json")).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print("data.json:", len(shots), "shots,", data["duration"], "frames")


if __name__ == "__main__":
    main()
