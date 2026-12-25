"""Check a finished video before it is posted. The file is only read.

  python qc_check.py "<video>" --out "<project>\\qc" --platform shorts

Checks the file format, loudness, silences, black or frozen frames and decode errors, then writes:
  qc.json            every result
  qc-sheet.jpg       16 frames across the video
  qc-safezones.jpg   6 frames with the areas the app's buttons and text usually cover shaded red

Exit code 1 means at least one FAIL. The safe zones are approximate; platforms move their buttons.
"""
import argparse
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

import ffcommon as ff

# Size, longest length in seconds, and the shaded areas as fractions: top, bottom, right-hand strip.
PLATFORMS = {
    "shorts": {"size": (1080, 1920), "max": 180, "zones": (0.12, 0.20, 0.13)},
    "reels": {"size": (1080, 1920), "max": 180, "zones": (0.12, 0.20, 0.13)},
    "tiktok": {"size": (1080, 1920), "max": 600, "zones": (0.12, 0.20, 0.13)},
    # Meta's guide for Reels ads keeps text out of the top 14%, bottom 35% and 6% at each side.
    "reels-ad": {"size": (1080, 1920), "max": 180, "zones": (0.14, 0.35, 0.06)},
    "youtube": {"size": (1920, 1080), "max": None, "zones": None},
    "square": {"size": (1080, 1080), "max": None, "zones": None},
}
COMMON_FPS = (23.976, 24, 25, 29.97, 30, 50, 59.94, 60)


def moov_first(path):
    """True if the index is at the front of an MP4, so it starts playing before it has fully loaded."""
    order = []
    with open(path, "rb") as handle:
        while len(order) < 12:
            header = handle.read(8)
            if len(header) < 8:
                break
            size, kind = struct.unpack(">I4s", header)
            if size == 1:
                size = struct.unpack(">Q", handle.read(8))[0] - 8
            order.append(kind)
            if size == 0 or kind in (b"moov", b"mdat") and {b"moov", b"mdat"} <= set(order):
                break
            handle.seek(size - 8, 1)
    if b"moov" not in order or b"mdat" not in order:
        return None
    return order.index(b"moov") < order.index(b"mdat")


def scan(path, has_audio):
    """One full decode that looks for black frames, frozen frames, silences and decode errors."""
    command = ["ffmpeg", "-hide_banner", "-nostats", "-loglevel", "level+info", "-i", str(path),
               "-map", "0:v:0", "-vf", "blackdetect=d=0.2:pic_th=0.98,freezedetect=n=0.003:d=2.5"]
    if has_audio:
        command += ["-map", "0:a:0", "-af", "silencedetect=noise=-40dB:d=0.6"]
    result = subprocess.run(command + ["-f", "null", "-"], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    log = result.stderr
    black = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)]
    freeze_starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", log)]
    freeze_lengths = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", log)]
    frozen = list(zip(freeze_starts, freeze_lengths))
    silence_starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    silence_ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    silences = list(zip(silence_starts, silence_ends))
    open_silence = silence_starts[len(silence_ends)] if len(silence_starts) > len(silence_ends) else None
    errors = [line for line in log.splitlines() if "[error]" in line or "[fatal]" in line]
    return {"black": black, "frozen": frozen, "silences": silences, "open_silence": open_silence,
            "errors": errors, "exit": result.returncode}


def frame_sheets(path, out, duration, zones):
    """Write the contact sheet, and the safe-zone sheet for vertical platforms."""
    sheet = out / "qc-sheet.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vf",
                    f"fps={16 / duration:.6f},scale=270:-2,tile=8x2", "-frames:v", "1", str(sheet)])
    made = [sheet] if sheet.exists() else []
    if zones:
        top, bottom, right = zones
        shade = "color=red@0.2:t=fill"
        boxes = (f"drawbox=x=0:y=0:w=iw:h=ih*{top}:{shade},"
                 f"drawbox=x=0:y=ih*{1 - bottom}:w=iw:h=ih*{bottom}:{shade},"
                 f"drawbox=x=iw*{1 - right}:y=ih*0.45:w=iw*{right}:h=ih*{0.55 - bottom}:{shade}")
        zone_sheet = out / "qc-safezones.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vf",
                        f"fps={6 / duration:.6f},{boxes},scale=360:-2,tile=6x1", "-frames:v", "1",
                        str(zone_sheet)])
        if zone_sheet.exists():
            made.append(zone_sheet)
    return made


def spans(items, limit=6):
    text = ", ".join(f"{start:.1f}-{end:.1f}s" for start, end in items[:limit])
    return text + (f" and {len(items) - limit} more" if len(items) > limit else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input")
    parser.add_argument("--out", required=True, help="folder for the report and frame sheets")
    parser.add_argument("--platform", choices=sorted(PLATFORMS), default="shorts")
    parser.add_argument("--target", type=float, default=-14.0, help="loudness target in LUFS (default -14)")
    parser.add_argument("--peak", type=float, default=-1.0, help="true peak limit in dBTP (default -1)")
    args = parser.parse_args()

    path = Path(args.input)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    preset = PLATFORMS[args.platform]
    results = []

    def add(level, check, detail):
        results.append({"level": level, "check": check, "detail": detail})

    info = ff.probe(path)
    video, audio = ff.stream(info, "video"), ff.stream(info, "audio")
    if not video:
        sys.exit("This file has no video stream.")
    duration = float(info["format"].get("duration") or 0)
    if duration <= 0:
        sys.exit("FFprobe could not read the length of this file.")

    # File format
    codec, pixels = video.get("codec_name"), video.get("pix_fmt")
    add("PASS" if codec == "h264" else "WARN", "video codec", codec)
    add("PASS" if pixels == "yuv420p" else "FAIL", "pixel format",
        pixels if pixels == "yuv420p" else f"{pixels}; some phones and apps will not play it, use yuv420p")
    width, height = int(video["width"]), int(video["height"])
    want_w, want_h = preset["size"]
    if (width, height) == (want_w, want_h):
        add("PASS", "frame size", f"{width}x{height}")
    elif abs(width / height - want_w / want_h) < 0.01:
        add("WARN", "frame size", f"{width}x{height}, right shape but {args.platform} is usually {want_w}x{want_h}")
    else:
        add("FAIL", "frame size", f"{width}x{height}, wrong shape for {args.platform} ({want_w}x{want_h})")
    fps, average = ff.rate(video.get("r_frame_rate")), ff.rate(video.get("avg_frame_rate"))
    if average and abs(fps - average) / average > 0.01:
        add("WARN", "frame rate", f"variable, about {average:.2f} fps; re-encode at a constant rate")
    elif min(abs(fps - common) for common in COMMON_FPS) > 0.02:
        add("WARN", "frame rate", f"{fps:.2f} fps is unusual")
    else:
        add("PASS", "frame rate", f"{fps:.2f} fps")
    if preset["max"] and duration > preset["max"]:
        add("WARN", "length", f"{duration:.1f}s is over the usual {preset['max']}s limit for {args.platform}")
    else:
        add("PASS", "length", f"{duration:.1f}s")
    if path.suffix.lower() in (".mp4", ".mov", ".m4v"):
        front = moov_first(path)
        add("PASS" if front else "WARN", "fast start",
            "index at the front" if front else "index at the end; export with -movflags +faststart")

    # Audio
    if not audio:
        add("FAIL", "audio", "no audio stream")
    else:
        sample_rate, channels = int(audio.get("sample_rate") or 0), int(audio.get("channels") or 0)
        fine = audio.get("codec_name") == "aac" and sample_rate in (44100, 48000) and channels == 2
        add("PASS" if fine else "WARN", "audio format",
            f"{audio.get('codec_name')}, {sample_rate} Hz, {channels} channel(s)" +
            ("" if fine else "; AAC stereo at 48000 Hz is the safe choice"))
        video_length, audio_length = float(video.get("duration") or duration), float(audio.get("duration") or duration)
        if abs(video_length - audio_length) > 0.15:
            add("WARN", "audio length", f"audio {audio_length:.2f}s but video {video_length:.2f}s")
        loud = ff.measure_loudness(path)
        off = abs(loud["input_i"] - args.target)
        add("PASS" if off <= 1 else "WARN" if off <= 2 else "FAIL", "loudness",
            f"{loud['input_i']:.1f} LUFS (target {args.target})")
        add("PASS" if loud["input_tp"] <= args.peak + 0.2 else "FAIL", "true peak",
            f"{loud['input_tp']:.1f} dBTP (limit {args.peak})")
        if loud["input_lra"] < 2:
            add("NOTE", "loudness range", f"{loud['input_lra']:.1f} LU, heavily compressed; listen for a flat, tiring sound")

    # Whole-file scan
    found = scan(path, bool(audio))
    if found["errors"] or found["exit"]:
        add("FAIL", "decode", f"{len(found['errors'])} error(s): " + " | ".join(found["errors"][:3]))
    else:
        add("PASS", "decode", "the whole file decodes cleanly")
    if found["black"]:
        level = "FAIL" if found["black"][0][0] < 0.05 else "WARN"
        add(level, "black frames", spans(found["black"]) +
            ("; the first frame is black, so the cover will be too" if level == "FAIL" else ""))
    else:
        add("PASS", "black frames", "none")
    if found["frozen"]:
        add("WARN", "frozen picture", spans([(start, start + length) for start, length in found["frozen"]]) +
            "; fine for a held graphic, a problem on a talking face")
    else:
        add("PASS", "frozen picture", "none over 2.5s")
    if audio:
        silences = list(found["silences"])
        if silences and silences[0][0] <= 0.05 and silences[0][1] > 0.3:
            add("WARN", "opening", f"the sound starts at {silences[0][1]:.2f}s; start on the first word")
            silences = silences[1:]
        if found["open_silence"] is not None and duration - found["open_silence"] > 0.5:
            add("WARN", "ending", f"silent from {found['open_silence']:.1f}s to the end")
        if silences:
            add("WARN", "silences", spans(silences))
        else:
            add("PASS", "silences", "none over 0.6s")

    sheets = frame_sheets(path, out, duration, preset["zones"])
    report = {"file": str(path), "platform": args.platform, "duration": round(duration, 3), "results": results,
              "sheets": [str(sheet) for sheet in sheets]}
    (out / "qc.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    for item in results:
        print(f"{item['level']:5} {item['check']:16} {item['detail']}")
    for sheet in sheets:
        print(f"look at {sheet}")
    failed = sum(item["level"] == "FAIL" for item in results)
    warned = sum(item["level"] == "WARN" for item in results)
    print(f"{failed} fail, {warned} warn. Report: {out / 'qc.json'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
