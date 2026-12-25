"""Turn a finished render into a named, loudness-checked file in exports. The source is only read.

  python export.py "<render.mp4>" --project first-video --platform shorts
  python export.py "<render.mp4>" --out "<project>\\render\\draft.mp4" --quality draft

With --project and --platform the file is saved as exports\\<project>_<platform>_v<N>.mp4, where N is one
higher than the newest version already there. Nothing in exports is ever overwritten.

The picture is copied untouched when it already fits the platform, which takes seconds. Otherwise it is
re-encoded with Intel Quick Sync, or x264 if Quick Sync is not available. The audio is set to -14 LUFS.
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

import ffcommon as ff

EXPORTS = ff.WORKSPACE / "exports"
SIZES = {"shorts": (1080, 1920), "reels": (1080, 1920), "tiktok": (1080, 1920),
         "youtube": (1920, 1080), "square": (1080, 1080)}
COPY_LIMIT = 20_000_000  # copy the picture only if it is already under 20 Mbps


def next_export(project, platform):
    name = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", Path(project).name.lower())
    name = re.sub(r"[^a-z0-9]+", "-", name).strip("-")
    if not name:
        sys.exit("--project needs a name such as first-video.")
    versions = [int(match.group(1)) for item in EXPORTS.glob(f"{name}_{platform}_v*.mp4")
                if (match := re.fullmatch(rf"{re.escape(name)}_{platform}_v(\d+)\.mp4", item.name))]
    return EXPORTS / f"{name}_{platform}_v{max(versions, default=0) + 1}.mp4"


def fit_filter(width, height, want_w, want_h, fit):
    """Return the scale filter, or None if the picture already has the right size."""
    if (width, height) == (want_w, want_h):
        return None
    if abs(width / height - want_w / want_h) < 0.01:
        return f"scale={want_w}:{want_h}:flags=lanczos,setsar=1"
    if fit == "crop":
        return (f"scale={want_w}:{want_h}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={want_w}:{want_h},setsar=1")
    if fit == "pad":
        return (f"scale={want_w}:{want_h}:force_original_aspect_ratio=decrease:flags=lanczos,"
                f"pad={want_w}:{want_h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1")
    sys.exit(f"The video is {width}x{height} but this platform needs {want_w}x{want_h}. "
             "Add --fit crop to fill the frame or --fit pad to add black bars.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input")
    parser.add_argument("--project", help="project name for the export file name")
    parser.add_argument("--platform", choices=sorted(SIZES))
    parser.add_argument("--out", help="write here instead of exports, for drafts and tests")
    parser.add_argument("--encoder", choices=["auto", "copy", "qsv", "x264"], default="auto")
    parser.add_argument("--quality", choices=["draft", "final"], default="final")
    parser.add_argument("--fit", choices=["crop", "pad"], help="what to do if the shape is wrong")
    parser.add_argument("--loudness", type=float, default=-14.0, help="target in LUFS (default -14)")
    parser.add_argument("--peak", type=float, default=-1.0, help="true peak limit in dBTP (default -1)")
    parser.add_argument("--keep-audio", action="store_true", help="copy the audio without changing its level")
    args = parser.parse_args()

    source = Path(args.input)
    if args.out:
        target = Path(args.out)
        if target.exists() and EXPORTS in target.resolve().parents:
            sys.exit(f"{target} already exists, and exports are never overwritten.")
    elif args.project and args.platform:
        target = next_export(args.project, args.platform)
    else:
        parser.error("give --project and --platform, or --out")
    ff.refuse_source_overwrite(source, target)

    info = ff.probe(source)
    video, audio = ff.stream(info, "video"), ff.stream(info, "audio")
    if not video:
        sys.exit("This file has no video stream.")
    duration = float(info["format"].get("duration") or 0)
    width, height = int(video["width"]), int(video["height"])
    scale = fit_filter(width, height, *SIZES[args.platform], args.fit) if args.platform else None

    bitrate = int(video.get("bit_rate") or info["format"].get("bit_rate") or 0)
    can_copy = (not scale and video.get("codec_name") == "h264" and video.get("pix_fmt") == "yuv420p"
                and 0 < bitrate <= COPY_LIMIT)
    encoder = args.encoder
    if encoder == "copy" and not can_copy:
        sys.exit("The picture can't be copied as it is (wrong size, codec or a very high bitrate). Use --encoder auto.")
    if encoder == "auto" and can_copy and args.quality == "final":
        encoder = "copy"

    command = ["ffmpeg", "-v", "error", "-y", "-i", str(source), "-map", "0:v:0"]
    if encoder == "copy":
        command += ["-c:v", "copy"]
    else:
        encoder, encode = ff.video_args(encoder, args.quality)
        if scale:
            command += ["-vf", scale]
        command += encode

    before = None
    if not audio:
        print("WARNING: this video has no sound.")
        command += ["-an"]
    elif args.keep_audio and audio.get("codec_name") == "aac":
        command += ["-map", "0:a:0", "-c:a", "copy"]
    else:
        command += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
        if not args.keep_audio:
            before = ff.measure_loudness(source, "", args.loudness, args.peak)
            command += ["-af", ff.loudnorm_filter(before, args.loudness, args.peak)]

    # Write beside the target under a temporary name, so exports only ever holds finished files.
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.stem + ".part.mp4")
    started = time.time()
    failed = subprocess.run(command + ["-movflags", "+faststart", str(part)]).returncode
    if not failed:
        made = float(ff.probe(part)["format"].get("duration") or 0)
        failed = abs(made - duration) > 0.25
    if failed:
        part.unlink(missing_ok=True)
        sys.exit("The export did not finish correctly, so nothing was saved.")
    if target.exists():
        if EXPORTS in target.resolve().parents:
            part.unlink(missing_ok=True)
            sys.exit(f"{target} appeared while exporting. Nothing was overwritten; run it again.")
        target.unlink()
    part.rename(target)

    print(f"picture: {encoder}, {time.time() - started:.0f}s for a {duration:.0f}s video")
    if before:
        print(f"audio before: {ff.describe_loudness(before)}")
    if audio:
        print(f"audio after:  {ff.describe_loudness(ff.measure_loudness(target))}")
    print(f"wrote {target} ({target.stat().st_size / 1_048_576:.1f} MB)")


if __name__ == "__main__":
    main()
