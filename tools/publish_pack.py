"""Gather what a finished video needs for posting. The video is only read.

  python publish_pack.py "<export.mp4>" --project "<project folder>"
  python publish_pack.py "<export.mp4>" --project "<project folder>" --cover-at 3.2

Writes into <project>\\publish:
  cover-options.jpg   8 numbered frames to choose a cover from, with their times
  cover.jpg           the frame at --cover-at, full size
  credits.txt         credit lines for every licensed sound, clip or image the project uses
  captions.srt        a copy of the project's subtitle file, if it has one
  post.md             title, description, hashtags and a posting checklist to fill in

post.md is only created if it is missing, so text already written there is kept.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import ffcommon as ff

TEXT_TYPES = {".py", ".json", ".txt", ".html", ".md", ".css", ".js", ".srt"}
SKIP_FOLDERS = {"node_modules", ".hyperframes", "publish", "qc"}
REQUIRED = ("by", "cc by", "cc-by")


def project_text(project):
    """All the small text files of a project joined together, to see which assets they mention."""
    parts = []
    for path in project.rglob("*"):
        if path.is_file() and path.suffix.lower() in TEXT_TYPES and not SKIP_FOLDERS & set(path.parts):
            if path.name.endswith(".license.json") or path.stat().st_size > 2_000_000:
                continue
            parts.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


def used_licenses(project):
    """License files for assets the project mentions by name, plus any stored inside the project."""
    text = project_text(project)
    found = {}
    for license_file in (ff.WORKSPACE / "assets").rglob("*.license.json"):
        asset = license_file.name[:-len(".license.json")]
        if asset in text or Path(asset).stem in text:
            found[asset] = license_file
    for license_file in project.rglob("*.license.json"):
        if not SKIP_FOLDERS & set(license_file.parts):
            found[license_file.name[:-len(".license.json")]] = license_file
    return found


def credit_lines(licenses):
    must, optional = [], []
    for asset, path in sorted(licenses.items()):
        try:
            info = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            must.append(f"{asset}: the license file could not be read, check it by hand")
            continue
        kind = str(info.get("license") or "").lower()
        line = info.get("attribution") or f"{info.get('title')} by {info.get('creator')}"
        (must if kind.startswith(REQUIRED) else optional).append(line)
    return must, optional


def cover_options(video, out, duration):
    """A sheet of 8 frames from the first 80% of the video, each stamped with its time."""
    times = [round(duration * 0.8 * (index + 0.5) / 8, 2) for index in range(8)]
    frames = []
    for index, moment in enumerate(times):
        frame = out / f".cover-{index}.jpg"
        label = f"drawtext=text='{moment}s':x=24:y=24:fontsize=110:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=12"
        grab = ["ffmpeg", "-v", "error", "-y", "-ss", str(moment), "-i", str(video), "-frames:v", "1"]
        subprocess.run(grab + ["-vf", f"{label},scale=360:-2", str(frame)], capture_output=True)
        if not frame.exists():
            # No usable font for the time stamp, so save the frame without it.
            subprocess.run(grab + ["-vf", "scale=360:-2", str(frame)])
        if frame.exists():
            frames.append(frame)
    if not frames:
        return None, times
    sheet = out / "cover-options.jpg"
    command = ["ffmpeg", "-v", "error", "-y"]
    for frame in frames:
        command += ["-i", str(frame)]
    command += ["-filter_complex", f"hstack=inputs={len(frames)}" if len(frames) > 1 else "null",
                "-frames:v", "1", str(sheet)]
    subprocess.run(command)
    for frame in frames:
        frame.unlink()
    return (sheet if sheet.exists() else None), times


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video")
    parser.add_argument("--project", required=True, help="the project folder")
    parser.add_argument("--cover-at", type=float, help="save the frame at this many seconds as cover.jpg")
    args = parser.parse_args()

    video, project = Path(args.video), Path(args.project)
    if not project.is_dir():
        sys.exit(f"{project} is not a folder.")
    duration = float(ff.probe(video)["format"].get("duration") or 0)
    out = project / "publish"
    out.mkdir(exist_ok=True)

    sheet, times = cover_options(video, out, duration)
    if sheet:
        print(f"cover options: {sheet} (times: {', '.join(str(moment) for moment in times)})")
    if args.cover_at is not None:
        cover = out / "cover.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(args.cover_at), "-i", str(video),
                        "-frames:v", "1", "-q:v", "2", str(cover)])
        print(f"cover: {cover}" if cover.exists() else "The cover frame could not be saved; check the time.")

    must, optional = credit_lines(used_licenses(project))
    credit_text = ["Credits that must appear in the post description:"]
    credit_text += [f"- {line}" for line in must] or ["- none"]
    credit_text += ["", "Used but credit is optional (CC0, public domain, Pexels):"]
    credit_text += [f"- {line}" for line in optional] or ["- none"]
    credit_text += ["", "This list is found by matching file names in the project's scripts.",
                    "If a sound was renamed or mixed in by hand, add its credit here yourself."]
    (out / "credits.txt").write_text("\n".join(credit_text) + "\n", encoding="utf-8")
    print(f"credits: {len(must)} required, {len(optional)} optional -> {out / 'credits.txt'}")

    subtitles = [path for path in project.rglob("*.srt") if not SKIP_FOLDERS & set(path.parts)]
    if subtitles:
        newest = max(subtitles, key=lambda path: path.stat().st_mtime)
        shutil.copyfile(newest, out / "captions.srt")
        print(f"captions: copied {newest.name}. Check it still matches the final cut before uploading it.")

    post = out / "post.md"
    if post.exists():
        print(f"kept your existing {post}")
    else:
        required = "\n".join(must) or "(none needed)"
        post.write_text(
            f"# Post: {video.stem}\n\n"
            f"Video: {video}\nLength: {duration:.0f}s\n\n"
            "## Title\n\n(under 60 characters, the main keyword early)\n\n"
            "## Description\n\n(first line is the hook, then what the viewer gets, then the call to action)\n\n"
            "## Hashtags\n\n(3 to 5, specific before broad)\n\n"
            f"## Credits to paste into the description\n\n{required}\n\n"
            "## Before posting\n\n"
            "- [ ] Watched the whole export with sound on\n"
            "- [ ] QC report has no FAIL\n"
            "- [ ] Names and numbers in captions are spelled right\n"
            "- [ ] Cover chosen\n"
            "- [ ] Credits pasted\n"
            "- [ ] Link or contact for the call to action is correct\n",
            encoding="utf-8")
        print(f"post draft: {post}")


if __name__ == "__main__":
    main()
