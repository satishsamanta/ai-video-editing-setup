"""Transcribe a video or audio file with Whisper, using the engine built into FFmpeg.

Examples:
  python transcribe.py "raw-videos/clip.mp4"
  python transcribe.py clip.mp4 --language hi --format json --out "projects/my-video"

Language defaults to auto-detect. Output defaults to a file beside the input.
Models live in tools/models/whisper as ggml-<name>.bin.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
BEST_MODEL = "large-v3-turbo-q5_0"
# FFmpeg writes one object per line and may not escape quotes, so don't parse it as JSON.
WORD_LINE = re.compile(r'^\{"start":(\d+),"end":(\d+),"text":"(.*)"\}\s*$')


def read_words(path):
    words = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = WORD_LINE.match(line)
        if match and match.group(3).strip():
            words.append({"word": match.group(3).strip(),
                          "start": int(match.group(1)) / 1000,
                          "end": int(match.group(2)) / 1000})
    return words


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input")
    parser.add_argument("--language", default="auto", help="language code such as en or hi (default: auto)")
    parser.add_argument("--format", choices=["srt", "text", "json"], default="srt")
    parser.add_argument("--model", help=f"model name (default: {BEST_MODEL} if present, otherwise base)")
    parser.add_argument("--queue", type=int, default=30,
                        help="seconds of audio Whisper sees at once; longer is more accurate (default: 30)")
    parser.add_argument("--out", help="output folder (default: same folder as the input)")
    parser.add_argument("--words", action="store_true",
                        help="write <name>.words.json with start and end seconds for every word")
    args = parser.parse_args()
    if args.words:
        args.format = "json"

    source = Path(args.input).resolve()
    if not source.is_file():
        sys.exit(f"File not found: {source}")
    if args.model is None:
        args.model = BEST_MODEL if (TOOLS / "models" / "whisper" / f"ggml-{BEST_MODEL}.bin").is_file() else "base"
    model = Path("models") / "whisper" / f"ggml-{args.model}.bin"
    if not (TOOLS / model).is_file():
        sys.exit(f"Model not found: {TOOLS / model}")

    # FFmpeg filter options can't safely hold Windows paths with colons or spaces,
    # so FFmpeg runs inside tools/ with relative paths and the result is moved after.
    work_dir = TOOLS / ".cache" / "transcribe"
    work_dir.mkdir(parents=True, exist_ok=True)
    temp_name = f"{uuid.uuid4().hex}.tmp"
    temp_file = work_dir / temp_name
    audio_filter = (
        "aresample=16000,aformat=channel_layouts=mono,"
        f"whisper=model={model.as_posix()}:language={args.language}:queue={args.queue}:"
        f"{'max_len=1:' if args.words else ''}"
        f"destination=.cache/transcribe/{temp_name}:format={args.format}"
    )
    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(source),
               "-vn", "-af", audio_filter, "-f", "null", "-"]
    result = subprocess.run(command, cwd=TOOLS)
    if result.returncode != 0 or not temp_file.is_file():
        temp_file.unlink(missing_ok=True)
        sys.exit(f"Transcription failed (FFmpeg exit code {result.returncode}).")

    folder = Path(args.out).resolve() if args.out else source.parent
    folder.mkdir(parents=True, exist_ok=True)
    if args.words:
        target = folder / f"{source.stem}.words.json"
        target.write_text(json.dumps(read_words(temp_file), indent=2, ensure_ascii=False), encoding="utf-8")
        temp_file.unlink()
        print(f"Saved: {target}")
        return
    extension ={"srt": "srt", "text": "txt", "json": "json"}[args.format]
    target = folder / f"{source.stem}.{extension}"
    shutil.move(str(temp_file), str(target))
    print(f"Saved: {target}")


if __name__ == "__main__":
    main()
