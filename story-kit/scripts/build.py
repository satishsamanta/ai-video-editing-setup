"""Timeline + audio mix for one story (the picture is the Remotion puppet render, scripts/render_anim.ps1).

  plan   -> edit/timeline.json (every shot, voice, sfx cue with exact times)
  audio  -> renders/mix.wav (voices + ambience + sfx + ducked music, about -14 LUFS)

python scripts/build.py plan audio            # whole story
UNTIL=s1b python scripts/build.py plan audio  # stop after scene s1b (a 2-minute preview; PowerShell: $env:UNTIL="s1b")

- script/sounds.json names the sound files, volumes, ambience beds and music.
- The title card comes after the scene that has `title_after`.
- Line `pre` / `hold` = extra silence before / after the voice; line `sfx` = [{name, at|after}] cues.
- Scenes with `music: "mystery"` get the night track instead of the main one (crossfaded).
"""
import json, subprocess, sys, os, re
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
ROOT = PROJ.parents[1]
SFX = ROOT / "assets" / "sfx"
MUS = ROOT / "assets" / "music"
FPS = 25

story = json.loads((PROJ / "script" / "story.json").read_text(encoding="utf-8"))
lines = json.loads((PROJ / "voice" / "lines.json").read_text(encoding="utf-8"))
OVR_PATH = PROJ / "edit" / "focus_overrides.json"
overrides = json.loads(OVR_PATH.read_text(encoding="utf-8")) if OVR_PATH.exists() else {}
UNTIL = os.environ.get("UNTIL")  # last scene id to include (preview)

TITLE_DUR = 4.2
END_HOLD = 2.2
MORAL_DUR, ENDCARD_DUR = 6.0, 5.6  # full film only: "आज की सीख" card + Like/Subscribe/Share end card (anim/src/Outro.tsx)

sounds = json.loads((PROJ / "script" / "sounds.json").read_text(encoding="utf-8"))
SFX_FILES = {k: SFX / v["file"] for k, v in sounds["sfx"].items()}
SFX_VOL = {k: v["volume"] for k, v in sounds["sfx"].items()}
AMB_FILES = {k: (v["file"], v["volume"]) for k, v in sounds["ambience"].items()}
# Extra one-shot SFX from scripts/stage/partN.py: SFX = [(scene_line, sfx, offset_from_voice_start, volume)]
CUE_SFX = []
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib
for _f in sorted((Path(__file__).parent / "stage").glob("part*.py")):
    CUE_SFX += getattr(importlib.import_module(f"stage.{_f.stem}"), "SFX", [])


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        print(" ".join(map(str, cmd))[:600])
        print(r.stderr[-3000:])
        raise SystemExit(f"failed: {cmd[0]}")
    return r


# ---------------------------------------------------------------- plan
def plan():
    t = 0.0
    shots, voices, cues, scenes_t, sections_t = [], [], [], [], []
    by_key = {f"{l['scene']}_{l['i']}": l for l in lines}
    shot_idx = 0
    title_start = None
    done = False
    secs = story["sections"]
    for si, sec in enumerate(secs):
        sec_start = t
        for ci, sc in enumerate(sec["scenes"]):
            sc_start = t
            n = len(sc["lines"])
            last_scene = ci == len(sec["scenes"]) - 1 or (UNTIL == sc["id"])
            for li, ln in enumerate(sc["lines"]):
                key = f"{sc['id']}_{li}"
                v = by_key[key]
                lead = 0.30 if li == 0 else 0.12
                if li == 0 and ci == 0:
                    lead = 0.45
                tail = 0.28
                if li == n - 1:
                    tail = 0.55
                if li == n - 1 and last_scene:
                    tail = 0.85
                if (si == len(secs) - 1 and ci == len(sec["scenes"]) - 1 and li == n - 1) or \
                        (UNTIL == sc["id"] and li == n - 1):
                    tail = END_HOLD
                lead += ln.get("pre", 0)
                tail += ln.get("hold", 0)
                dur = round(lead + v["dur"] + tail, 3)
                focus = overrides.get(key, {}).get("focus", ln["focus"])
                shot = {
                    "key": key, "section": sec["id"], "scene": sc["id"], "start": round(t, 3), "dur": dur,
                    "focus": focus, "who": ln["who"], "text": ln["text"],
                    "first_in_scene": li == 0, "last_in_scene": li == n - 1,
                    "first_in_section": li == 0 and ci == 0,
                    "last_in_section": li == n - 1 and last_scene,
                    "punch": ln["text"].rstrip().endswith("!") and ln["who"] != "narrator",
                    "idx": shot_idx,
                }
                shot.update({k: v2 for k, v2 in overrides.get(key, {}).items() if k != "focus"})
                shots.append(shot)
                vs = round(t + lead, 3)
                voices.append({"file": v["file"], "start": vs, "dur": v["dur"], "who": ln["who"],
                               "text": ln["text"], "key": key})
                for c in ln.get("sfx", []):
                    at = vs + c["at"] if "at" in c else vs + v["dur"] + c["after"]
                    cues.append({"sfx": c["name"], "at": round(at, 3), "vol": c.get("vol", SFX_VOL.get(c["name"], 0.4))})
                shot_idx += 1
                t += dur
            scenes_t.append({"scene": sc["id"], "start": round(sc_start, 3), "end": round(t, 3),
                             "ambience": sc.get("ambience", "none"), "section": sec["id"],
                             "music": sc.get("music", "main")})
            if sc.get("title_after"):
                title_start = round(t, 3)
                t += TITLE_DUR
            if UNTIL == sc["id"]:
                done = True
                break
        sections_t.append({"id": sec["id"], "start": round(sec_start, 3), "end": round(t, 3)})
        if done:
            break
    if title_start is None:  # no cold open: title at the very start
        raise SystemExit("story has no title_after scene")
    # transition sfx (not on the cold open's first shot: it starts from black with the night ambience)
    for s in shots:
        if s["start"] < 0.1:
            continue
        if s["first_in_section"] or abs(s["start"] - title_start - TITLE_DUR) < 0.01:
            cues.append({"sfx": "whoosh", "at": s["start"] - 0.25, "vol": 0.5})
        elif s["first_in_scene"]:
            cues.append({"sfx": "whoosh", "at": s["start"] - 0.18, "vol": 0.26})
    vstart = {v["key"]: v["start"] for v in voices}
    for key, name, off, vol in CUE_SFX:
        if key in vstart:
            cues.append({"sfx": name, "at": round(vstart[key] + off, 3), "vol": vol})
    outro_start = None
    if not UNTIL:  # moral card + end card after the last line (music runs on under them)
        outro_start = round(t, 3)
        t += MORAL_DUR + ENDCARD_DUR
        cues += [{"sfx": "chime", "at": outro_start + 0.25, "vol": 0.3}, {"sfx": "whoosh", "at": outro_start + MORAL_DUR - 0.1, "vol": 0.45},
                 {"sfx": "chime", "at": outro_start + MORAL_DUR + 1.85, "vol": 0.25}]
    cues.append({"sfx": "whoosh", "at": title_start + 0.05, "vol": 0.5})
    cues.append({"sfx": "chime", "at": title_start + 0.3, "vol": 0.25})
    tl = {"total": round(t, 3), "title_dur": TITLE_DUR, "title_start": title_start, "outro_start": outro_start, "moral_dur": MORAL_DUR, "shots": shots,
          "voices": voices, "cues": sorted(cues, key=lambda c: c["at"]), "scenes": scenes_t, "sections": sections_t}
    (PROJ / "edit").mkdir(exist_ok=True)
    (PROJ / "renders").mkdir(exist_ok=True)
    Path(os.environ.get("TL_OUT", PROJ / "edit" / "timeline.json")).write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"timeline: {len(shots)} shots, {t:.1f}s ({int(t // 60)}:{t % 60:04.1f}), title at {title_start:.2f}s")
    return tl


def load_tl():
    return json.loads((PROJ / "edit" / "timeline.json").read_text(encoding="utf-8"))


def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1])


MUSIC_MAIN = os.environ.get("MUSIC_MAIN", sounds["music"]["main"])
MUSIC_NIGHT = sounds["music"]["mystery"]
NARR_VOL = float(os.environ.get("NARR_VOL", "1.6"))  # same as the characters; lower it for a louder narrator voice
MUSIC_VOL = float(os.environ.get("MUSIC_VOL", "0.18"))
NIGHT_VOL = 0.6                                          # night track level before MUSIC_VOL
XF = 1.2                                                 # music crossfade (s)


def music_runs(tl):
    """[(kind, start, end)] — consecutive scenes with the same music joined; the title keeps the previous run."""
    runs = []
    for s in tl["scenes"]:
        kind = "night" if s["music"] == "mystery" else "main"
        if runs and runs[-1][0] == kind:
            runs[-1][2] = s["end"]
        else:
            if runs:
                runs[-1][2] = s["start"]  # stretch over a title card / gap
            runs.append([kind, s["start"], s["end"]])
    runs[-1][2] = tl["total"]
    return runs


# ---------------------------------------------------------------- audio
def audio():
    tl = load_tl()
    total = tl["total"]
    inputs, fc, voice_labels, fx_labels = [], [], [], []

    def add(path, pre=None):
        if pre:
            inputs.extend(pre)
        inputs.extend(["-i", str(path)])
        return len([x for x in inputs if x == "-i"]) - 1

    for k, v in enumerate(tl["voices"]):
        i = add(PROJ / "voice" / v["file"])
        ms = int(v["start"] * 1000)
        fc.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=70,"
                  f"acompressor=threshold=-20dB:ratio=3:attack=5:release=80,volume={NARR_VOL if v['who'] == 'narrator' else 1.6},adelay={ms}|{ms}[vo{k}]")
        voice_labels.append(f"[vo{k}]")
    for k, c in enumerate(tl["cues"]):
        i = add(SFX_FILES[c["sfx"]])
        ms = max(0, int(c["at"] * 1000))
        fc.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={c['vol']},adelay={ms}|{ms}[fx{k}]")
        fx_labels.append(f"[fx{k}]")
    for k, s in enumerate(tl["scenes"]):
        if s["ambience"] not in AMB_FILES:
            continue
        f, vol = AMB_FILES[s["ambience"]]
        st, en = s["start"], s["end"]
        if abs(en - tl["title_start"]) < 0.01:
            en += 1.5  # night ambience fades out under the title
        d = en - st
        i = add(SFX / f, ["-stream_loop", "-1", "-t", f"{d + 1:.3f}"])
        ms = int(st * 1000)
        fc.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{d:.3f},asetpts=PTS-STARTPTS,"
                  f"afade=t=in:d={0.4 if st > 0 else 1.5},afade=t=out:st={max(0, d - 0.8):.3f}:d=0.8,volume={vol},"
                  f"adelay={ms}|{ms}[am{k}]")
        fx_labels.append(f"[am{k}]")
    # music runs, crossfaded
    main = Path(MUSIC_MAIN) if os.path.isabs(MUSIC_MAIN) else MUS / MUSIC_MAIN
    gain = 10 ** ((-11.0 - lufs(main)) / 20)
    print(f"music bed {main.name}: gain {gain:.2f}")
    mlabels = []
    night_pos = 8.0  # the night track starts 8 s in and continues where it left off
    for k, (kind, a, b) in enumerate(music_runs(tl)):
        a0 = max(0.0, a - XF / 2)
        b1 = min(total, b + XF / 2)
        d = b1 - a0
        if kind == "main":
            i = add(main, ["-stream_loop", "-1", "-t", f"{a0 + d + 1:.3f}"])
            src = f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain:.3f},atrim={a0:.3f}:{a0 + d:.3f}"
        else:
            i = add(MUS / MUSIC_NIGHT, ["-stream_loop", "-1", "-ss", f"{night_pos:.2f}", "-t", f"{d + 1:.3f}"])
            src = f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={NIGHT_VOL},atrim=0:{d:.3f}"
            night_pos += d
        fin = 1.5 if a0 == 0 else XF
        fout = 3.0 if b1 >= total - 0.01 else XF
        ms = int(a0 * 1000)
        fc.append(f"{src},asetpts=PTS-STARTPTS,afade=t=in:d={fin},afade=t=out:st={d - fout:.3f}:d={fout},"
                  f"adelay={ms}|{ms}[mu{k}]")
        mlabels.append(f"[mu{k}]")
    fc.append("".join(mlabels) + f"amix=inputs={len(mlabels)}:normalize=0,volume={MUSIC_VOL}[music]")
    nv = len(voice_labels)
    fc.append("".join(voice_labels) + f"amix=inputs={nv}:normalize=0,asplit=2[vbus][vk0]")
    # pad the ducking key to the full length: sidechaincompress stops when its key stream ends, which cut the music
    # (and the outro under it) at the last voice line
    fc.append(f"[vk0]apad=whole_dur={total:.3f}[vkey]")
    fc.append("[music][vkey]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=450:makeup=1[mduck]")
    fc.append("".join(fx_labels) + f"amix=inputs={len(fx_labels)}:normalize=0[fxbus]")
    fc.append(f"[vbus][fxbus][mduck]amix=inputs=3:normalize=0,apad,atrim=0:{total:.3f},"
              f"alimiter=limit=0.5:level=0:attack=2:release=60,volume=5.9dB,alimiter=limit=0.66:level=0:attack=1:release=50[out]")
    script = PROJ / "edit" / "fc_audio.txt"
    script.write_text(";\n".join(fc), encoding="utf-8")
    out = os.environ.get("MIX_OUT", str(PROJ / "renders" / "mix.wav"))
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-t", f"{total:.3f}", "-/filter_complex", str(script),
         "-map", "[out]", "-ar", "48000", "-c:a", "pcm_s16le", out])
    print(f"audio done: {out}  {lufs(out):.1f} LUFS")


if __name__ == "__main__":
    for st in sys.argv[1:] or ["plan", "audio"]:
        {"plan": plan, "audio": audio}[st]()
