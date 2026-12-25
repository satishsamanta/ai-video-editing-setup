"""Cut chosen ranges out of a long video as separate clips, for making shorts. The source is only read.

  python make_clips.py "<video>" "<clips.json>" --out "<project>\\clips" --words "<words.json>" --vertical

clips.json is a list such as:
  [{"name": "pricing-mistake", "start": 124.3, "end": 158.0, "x": 0.5}]

  name        used for the file name
  start, end  seconds in the source video
  x           with --vertical: where the 9:16 crop sits across a wide frame, 0 left to 1 right (default 0.5)

With --words, each clip gets a <name>.words.json with timings shifted to the clip, so it does not need
transcribing again. Clips are high-quality working files for editing, not finished exports.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import ffcommon as ff


def read_clips(path, duration):
    try:
        clips = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        sys.exit(f"Could not read {path}: {error}")
    if not isinstance(clips, list) or not clips:
        sys.exit("clips.json must be a list with at least one clip.")
    names = set()
    for number, clip in enumerate(clips, 1):
        try:
            clip["start"], clip["end"] = float(clip["start"]), float(clip["end"])
        except (KeyError, TypeError, ValueError):
            sys.exit(f"Clip {number} needs numeric start and end times.")
        clip["name"] = re.sub(r"[^a-z0-9]+", "-", str(clip.get("name") or f"clip-{number}").lower()).strip("-")
        clip["x"] = min(1.0, max(0.0, float(clip.get("x", 0.5))))
        if clip["name"] in names:
            sys.exit(f"Two clips are named {clip['name']}. Give each a different name.")
        names.add(clip["name"])
        if not 0 <= clip["start"] < clip["end"] <= duration + 0.05:
            sys.exit(f"Clip {clip['name']}: {clip['start']}-{clip['end']}s is outside the video (0-{duration:.1f}s).")
    return clips


def clip_words(words, start, end):
    kept = []
    for word in words:
        if word["start"] >= start - 0.05 and word["end"] <= end + 0.05:
            kept.append({**word, "start": round(max(0.0, word["start"] - start), 3),
                         "end": round(min(end, word["end"]) - start, 3)})
    return kept


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input")
    parser.add_argument("clips", help="clips.json")
    parser.add_argument("--out", required=True, help="folder for the clips")
    parser.add_argument("--words", help="words.json from transcribe.py --words")
    parser.add_argument("--vertical", action="store_true", help="crop a wide video to 1080x1920")
    parser.add_argument("--encoder", choices=["auto", "qsv", "x264"], default="auto")
    args = parser.parse_args()

    info = ff.probe(args.input)
    video, audio = ff.stream(info, "video"), ff.stream(info, "audio")
    if not video:
        sys.exit("This file has no video stream.")
    duration = float(info["format"].get("duration") or 0)
    clips = read_clips(args.clips, duration)
    words = None
    if args.words:
        words = json.loads(Path(args.words).read_text(encoding="utf-8-sig"))

    width, height = int(video["width"]), int(video["height"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    encoder, encode = ff.video_args(args.encoder, "master")

    for clip in clips:
        length = clip["end"] - clip["start"]
        target = out / f"{clip['name']}.mp4"
        ff.refuse_source_overwrite(args.input, target)
        command = ["ffmpeg", "-v", "error", "-y", "-ss", f"{clip['start']:.3f}", "-t", f"{length:.3f}",
                   "-i", str(args.input), "-map", "0:v:0"]
        if args.vertical and width / height > 9 / 16 + 0.01:
            command += ["-vf", f"crop=trunc(ih*9/32)*2:ih:(iw-ow)*{clip['x']}:0,scale=1080:1920:flags=lanczos,setsar=1"]
        command += encode
        if audio:
            fade = f"afade=t=in:d=0.03,afade=t=out:st={max(0.0, length - 0.03):.3f}:d=0.03"
            command += ["-map", "0:a:0", "-af", fade, "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        if subprocess.run(command + ["-movflags", "+faststart", str(target)]).returncode:
            sys.exit(f"FFmpeg reported an error on {clip['name']}; that clip is not complete.")
        note = ""
        if words is not None:
            kept = clip_words(words, clip["start"], clip["end"])
            (out / f"{clip['name']}.words.json").write_text(json.dumps(kept, indent=2, ensure_ascii=False),
                                                           encoding="utf-8")
            note = f", {len(kept)} words"
        if length > 180:
            note += ", over 3 minutes so too long for most shorts"
        print(f"wrote {target} ({length:.1f}s, {encoder}{note})", flush=True)


if __name__ == "__main__":
    main()
