"""renders/mix_steps.wav = renders/mix.wav + quiet footsteps at the heel strikes in edit/steps.json (from anim.ts)."""
import json, subprocess
from pathlib import Path
import numpy as np

PROJ = Path(__file__).resolve().parents[1]
SFX = PROJ.parents[1] / "assets" / "sfx"
FILES = ["dirt-gravel-footstep-1_507d3d6c.mp3", "dirt-gravel-footstep-2_3f53e36d.mp3", "a-step-on-dirt-wav_4b3f6718.mp3"]
SR = 48000


def load(p, ch=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).copy()


mix = load(PROJ / "renders" / "mix.wav")
steps = json.loads((PROJ / "edit" / "steps.json").read_text())
snd = []
for f in FILES:
    s = load(SFX / f)
    s = s / (np.abs(s).max() + 1e-6)
    snd.append(s[: int(0.45 * SR)] * np.linspace(1, 0.2, min(len(s), int(0.45 * SR)))[:, None])
story = json.loads((PROJ / "script" / "story.json").read_text(encoding="utf-8"))
GAIN = story.get("step_volume", {})  # louder or softer steps per character, e.g. {"grandma": 0.11}
steps = [st for st in steps if GAIN.get(st["who"], 1) > 0]  # volume 0 = no footsteps
for i, st in enumerate(steps):
    s = snd[i % len(snd)] * GAIN.get(st["who"], 0.15) * (1.1 if st["run"] else 1.0)
    pan = 0.5
    a = int(st["f"] / 25 * SR)
    b = min(len(mix), a + len(s))
    if a < len(mix):
        mix[a:b] += s[: b - a]
out = PROJ / "renders" / "mix_steps.wav"
# 4x oversampled limiter keeps the true peak under about -2.5 dBTP, so the AAC encode stays below the -1 dBTP QC limit
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                "-af", f"aresample={SR * 4},alimiter=limit=0.70:level=0:attack=1:release=50,aresample={SR}", "-c:a", "pcm_s16le",
                str(out)], input=np.clip(mix, -1, 1).astype(np.float32).tobytes(), check=True)
print(len(steps), "steps ->", out)
