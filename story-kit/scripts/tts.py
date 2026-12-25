"""Generate one voice clip per script line with edge-tts (free Microsoft neural voices).

Output: voice/<scene>_<n>.mp3 and voice/lines.json with durations.
"""
import asyncio, json, subprocess, sys
from pathlib import Path
import edge_tts

PROJ = Path(__file__).resolve().parents[1]
story = json.loads((PROJ / "script" / "story.json").read_text(encoding="utf-8"))
OUT = PROJ / "voice"
OUT.mkdir(exist_ok=True)


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return float(r.stdout.strip())


async def one(sem, path, text, v):
    async with sem:
        if path.exists() and path.stat().st_size > 1000:
            return
        for attempt in range(4):
            try:
                c = edge_tts.Communicate(text, v["voice"], rate=v["rate"], pitch=v["pitch"])
                await c.save(str(path))
                return
            except Exception as e:  # network hiccup
                print("retry", path.name, e, file=sys.stderr)
                await asyncio.sleep(2 + attempt * 2)
        raise RuntimeError(f"TTS failed for {path.name}")


async def main():
    sem = asyncio.Semaphore(8)
    tasks, index = [], []
    for sec in story["sections"]:
        for sc in sec["scenes"]:
            for i, ln in enumerate(sc["lines"]):
                p = OUT / f"{sc['id']}_{i}.mp3"
                vkey = ln.get("voice") or (ln["who"] + "_disguise" if ln.get("disguise") else ln["who"])
                v = {**story["voices"][vkey], **ln.get("tts_voice", {})}  # per-line rate/pitch tweak
                tasks.append(one(sem, p, ln.get("tts", ln["text"]), v))
                index.append({"section": sec["id"], "scene": sc["id"], "i": i, "file": p.name, **ln})
    await asyncio.gather(*tasks)
    total = 0
    for it in index:
        it["dur"] = round(dur(OUT / it["file"]), 3)
        total += it["dur"]
    (OUT / "lines.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(index)} lines, {total:.1f}s of speech")

asyncio.run(main())
