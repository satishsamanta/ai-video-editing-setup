"""Cut silences, filler sounds and chosen takes out of talking-head footage.

The source file is only read. Work in two steps so the cuts can be checked first:

  python autocut.py plan "<video>" --words "<name.words.json>" --out "<plan.json>"
  python autocut.py render "<plan.json>" "<output.mp4>"

`plan` writes the list of cuts and prints a summary. Add --remove 12.3-14.1 for a bad take.
`render` writes the video and <output>.words.json, the word timings moved to the new timeline.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import wave
from fractions import Fraction
from pathlib import Path

import numpy as np

PLAN_RATE = 16000
HOP = 160  # 10 ms at the plan sample rate
RENDER_RATE = 48000
FILLERS = {"um", "umm", "uh", "uhh", "uhm", "er", "erm", "ah", "ahh", "hmm", "hm", "mm", "mmm",
           "\u0905\u0902", "\u0905\u092e\u094d\u092e", "\u0909\u092e", "\u0909\u092e\u094d\u092e", "\u0939\u092e\u094d\u092e"}


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=avg_frame_rate:format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    info = json.loads(out)
    return Fraction(info["streams"][0]["avg_frame_rate"]), float(info["format"]["duration"])


def read_audio(path, rate, channels):
    """Decode the first audio track to 16-bit samples, starting at the same zero point as the video."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-af", "aresample=async=1:first_pts=0",
         "-ac", str(channels), "-ar", str(rate), "-f", "s16le", "-"],
        capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).reshape(-1, channels)


def find_silences(samples, threshold_below_speech, min_seconds):
    """Return (start, end) seconds of quiet runs. The threshold follows the level of this recording."""
    mono = samples[:, 0].astype(np.float32) / 32768
    count = len(mono) // HOP
    power = np.square(mono[:count * HOP]).reshape(count, HOP).mean(axis=1)
    level = 10 * np.log10(np.maximum(power, 1e-10))
    heard = level[level > -70]
    if heard.size == 0:
        return []
    threshold = np.percentile(heard, 90) - threshold_below_speech
    quiet = np.concatenate(([False], level < threshold, [False]))
    edges = np.flatnonzero(quiet[1:] != quiet[:-1])
    hop_seconds = HOP / PLAN_RATE
    return [(a * hop_seconds, b * hop_seconds)
            for a, b in zip(edges[::2], edges[1::2]) if (b - a) * hop_seconds >= min_seconds]


def clean(word):
    return re.sub(r"[^\w\u0900-\u097f]", "", word).lower()


def find_repeats(words, longest=6):
    """Find a word or phrase said twice in a row. These are often false starts, but can be deliberate."""
    found, tokens, i = [], [clean(w["word"]) for w in words], 0
    while i < len(tokens):
        for n in range(longest, 0, -1):
            first, second = tokens[i:i + n], tokens[i + n:i + 2 * n]
            if len(second) == n and first == second and all(first):
                found.append({"start": words[i]["start"], "end": words[i + n - 1]["end"],
                              "text": " ".join(w["word"] for w in words[i:i + 2 * n])})
                i += n - 1
                break
        i += 1
    return found


def merge(spans):
    merged = []
    for start, end, *rest in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def parse_range(text):
    match = re.fullmatch(r"([\d.]+)-([\d.]+)", text)
    if not match or float(match[1]) >= float(match[2]):
        raise argparse.ArgumentTypeError(f"expected START-END in seconds, got {text}")
    return float(match[1]), float(match[2])


def plan(args):
    source = Path(args.input).resolve()
    if not source.is_file():
        sys.exit(f"File not found: {source}")
    fps, duration = probe(source)
    if args.fps:
        fps = Fraction(args.fps)
    pad = args.pad
    removed = []
    for start, end in find_silences(read_audio(source, PLAN_RATE, 1), args.silence_db, args.min_silence):
        cut_start = 0 if start <= 0.02 else start + pad
        cut_end = duration if end >= duration - 0.05 else end - pad
        if cut_end > cut_start:
            removed.append({"start": round(cut_start, 3), "end": round(cut_end, 3), "reason": "silence"})

    words, suggestions = [], []
    if args.words:
        words = json.loads(Path(args.words).read_text(encoding="utf-8"))
        extra = {clean(w) for w in args.filler}
        for w in words:
            if clean(w["word"]) in FILLERS | extra and w["end"] > w["start"]:
                removed.append({"start": w["start"], "end": w["end"], "reason": "filler", "text": w["word"]})
        suggestions = find_repeats(words)
    for start, end in args.remove:
        removed.append({"start": start, "end": min(end, duration), "reason": "chosen"})

    removed.sort(key=lambda r: r["start"])
    cuts = merge([(r["start"], r["end"]) for r in removed])
    # Work in whole frames so picture and sound stay the same length.
    total = int(round(duration * fps))
    keep, cursor = [], 0
    for start, end in cuts + [[duration, duration]]:
        first_cut = int(round(start * fps))
        if first_cut - cursor >= max(1, int(round(args.min_keep * fps))):
            keep.append([cursor, first_cut])
        cursor = max(cursor, int(round(end * fps)))
    if keep:
        keep[-1][1] = min(keep[-1][1], total)
    if not keep:
        sys.exit("Nothing would be left after these cuts.")

    kept_seconds = float(sum(b - a for a, b in keep) / fps)
    result = {
        "source": str(source), "fps": str(fps), "source_seconds": round(duration, 3),
        "kept_seconds": round(kept_seconds, 3), "words": str(Path(args.words).resolve()) if args.words else None,
        "keep_frames": keep, "removed": removed, "possible_repeats_not_cut": suggestions,
    }
    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    counts = {r: sum(1 for x in removed if x["reason"] == r) for r in ("silence", "filler", "chosen")}
    print(f"Saved: {out}")
    print(f"{duration:.2f}s -> {kept_seconds:.2f}s, {len(keep)} pieces, cuts: {counts}, "
          f"possible repeats to review: {len(suggestions)}")


def remap_words(words, keep, fps):
    moved, offset = [], Fraction(0)
    for first, last in keep:
        start, end = first / fps, last / fps
        for w in words:
            middle = (w["start"] + w["end"]) / 2
            if float(start) <= middle < float(end):
                moved.append({"word": w["word"],
                              "start": round(max(w["start"] - float(start), 0) + float(offset), 3),
                              "end": round(min(w["end"], float(end)) - float(start) + float(offset), 3)})
        offset += end - start
    return moved


def render(args):
    data = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    source, keep, fps = Path(data["source"]), data["keep_frames"], Fraction(data["fps"])
    output = Path(args.output).resolve()
    if output == source:
        sys.exit("The output must be a different file from the source.")
    output.parent.mkdir(parents=True, exist_ok=True)

    audio = read_audio(source, RENDER_RATE, 2)
    fade = int(RENDER_RATE * args.fade_ms / 1000)
    ramp = np.linspace(0, 1, fade, endpoint=False)[:, None]
    pieces = []
    for i, (first, last) in enumerate(keep):
        a, b = int(round(first / fps * RENDER_RATE)), int(round(last / fps * RENDER_RATE))
        piece = audio[a:b].astype(np.float32)
        piece = np.pad(piece, ((0, max(0, b - a - len(piece))), (0, 0)))
        if i > 0 and len(piece) >= fade:
            piece[:fade] *= ramp
        if i < len(keep) - 1 and len(piece) >= fade:
            piece[-fade:] *= ramp[::-1]
        pieces.append(piece)
    joined = np.concatenate(pieces).astype(np.int16)

    # select on the frame number is exact and streams, so long footage does not fill the RAM.
    chosen = "+".join(f"between(n,{a},{b - 1})" for a, b in keep)
    # The fps filter makes the time base one frame, so N is the exact timestamp. Dividing by the rate can round down.
    graph = f"[0:v:0]fps={fps}:start_time=0,select='{chosen}',setpts=N[v]"
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".autocut-") as temp:
        wav_path, graph_path = Path(temp) / "audio.wav", Path(temp) / "graph.txt"
        with wave.open(str(wav_path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(RENDER_RATE)
            w.writeframes(joined.tobytes())
        graph_path.write_text(graph, encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(source), "-i", str(wav_path),
             "-/filter_complex", str(graph_path), "-map", "[v]", "-map", "1:a:0", "-fps_mode", "passthrough",
             "-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf), "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(output)],
            check=True)

    print(f"Saved: {output}")
    if data.get("words"):
        words = json.loads(Path(data["words"]).read_text(encoding="utf-8"))
        target = output.with_suffix(".words.json")
        target.write_text(json.dumps(remap_words(words, keep, fps), indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Saved: {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = parser.add_subparsers(dest="step", required=True)

    p = steps.add_parser("plan", help="work out the cuts and save them for review")
    p.add_argument("input")
    p.add_argument("--out", required=True, help="where to save the plan JSON")
    p.add_argument("--words", help="<name>.words.json from transcribe.py; needed to find filler sounds")
    p.add_argument("--silence-db", type=float, default=28, help="how far below speech counts as silence (default 28)")
    p.add_argument("--min-silence", type=float, default=0.3, help="shortest pause to cut, in seconds (default 0.3)")
    p.add_argument("--pad", type=float, default=0.07, help="seconds of pause kept each side of a cut (default 0.07)")
    p.add_argument("--min-keep", type=float, default=0.1, help="drop kept pieces shorter than this (default 0.1)")
    p.add_argument("--filler", action="append", default=[], help="another filler word to cut; can be repeated")
    p.add_argument("--remove", action="append", default=[], type=parse_range, metavar="START-END",
                   help="cut this range too, in seconds; can be repeated")
    p.add_argument("--fps", help="output frame rate (default: same as the source)")
    p.set_defaults(run=plan)

    r = steps.add_parser("render", help="write the cut video")
    r.add_argument("plan")
    r.add_argument("output")
    r.add_argument("--fade-ms", type=float, default=30, help="audio fade at each cut (default 30)")
    r.add_argument("--crf", type=int, default=14, help="x264 quality (default 14)")
    r.add_argument("--preset", default="medium", help="x264 preset (default medium)")
    r.set_defaults(run=render)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
