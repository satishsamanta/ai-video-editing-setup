"""Shared FFmpeg helpers for the workspace tools: probing, picking a video encoder, loudness.

Not run on its own. Imported by audio_polish.py, qc_check.py, export.py, make_clips.py and publish_pack.py.
"""
import functools
import json
import re
import subprocess
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent.parent
RAW = WORKSPACE / "raw-videos"


def probe(path):
    """Return ffprobe's format and stream details for a file."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise SystemExit(f"Could not read {path}: {result.stderr.strip()[:300]}")
    return json.loads(result.stdout)


def stream(info, kind):
    """First video or audio stream, or None."""
    for item in info.get("streams", []):
        if item.get("codec_type") == kind:
            return item
    return None


def rate(text):
    """Turn '30000/1001' into a number."""
    try:
        top, _, bottom = (text or "0").partition("/")
        return float(top) / float(bottom or 1)
    except (ValueError, ZeroDivisionError):
        return 0.0


def refuse_source_overwrite(source, output):
    """Stop before a tool writes over its own input or into raw-videos."""
    source, output = Path(source).resolve(), Path(output).resolve()
    if source == output:
        raise SystemExit("The output is the same file as the input. Choose another output path.")
    if RAW in output.parents:
        raise SystemExit("raw-videos is read-only. Write the output to the project folder.")


@functools.lru_cache(maxsize=None)
def qsv_works():
    """Check once whether Intel Quick Sync can encode H.264 here. It is about 2.5 times faster than x264 on this PC."""
    test = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=0.5",
            "-c:v", "h264_qsv", "-global_quality", "22", "-f", "null", "-"]
    try:
        return subprocess.run(test, capture_output=True, timeout=90).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def video_args(encoder="auto", quality="final"):
    """Return (encoder name, FFmpeg arguments). Quality is draft, final or master (near-lossless working file)."""
    if encoder == "auto":
        encoder = "qsv" if qsv_works() else "x264"
    if encoder == "qsv":
        level = {"draft": 28, "final": 20, "master": 14}[quality]
        return "qsv", ["-c:v", "h264_qsv", "-preset", "medium", "-global_quality", str(level),
                       "-profile:v", "high", "-pix_fmt", "nv12"]
    level = {"draft": 26, "final": 18, "master": 12}[quality]
    preset = "veryfast" if quality == "draft" else "medium"
    return "x264", ["-c:v", "libx264", "-preset", preset, "-crf", str(level),
                    "-profile:v", "high", "-pix_fmt", "yuv420p"]


def measure_loudness(path, filters="", target=-14.0, peak=-1.0):
    """Measure a file's loudness after the given filters. Returns loudnorm's numbers as floats."""
    chain = (filters + "," if filters else "") + f"loudnorm=I={target}:TP={peak}:LRA=11:print_format=json"
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0", "-vn", "-af", chain,
         "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    found = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", result.stderr, re.S)
    if result.returncode or not found:
        raise SystemExit(f"Could not measure the audio of {path}: {result.stderr.strip()[-300:]}")
    data = json.loads(found[-1])
    return {key: float(value) for key, value in data.items() if key != "normalization_type"}


def loudnorm_filter(measured, target=-14.0, peak=-1.0):
    """Second-pass loudnorm using the measured values, so the gain is one steady change instead of pumping."""
    if measured["input_i"] == float("-inf"):
        raise SystemExit("The audio is silent, so there is nothing to set the loudness of.")
    spread = min(50.0, max(11.0, measured["input_lra"]))
    return (f"loudnorm=I={target}:TP={peak}:LRA={spread:.1f}"
            f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}"
            f":measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}"
            f":offset={measured['target_offset']}:linear=true")


def describe_loudness(measured):
    return (f"{measured['input_i']:.1f} LUFS, true peak {measured['input_tp']:.1f} dBTP, "
            f"range {measured['input_lra']:.1f} LU")
