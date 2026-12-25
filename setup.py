"""Set up the video editing workspace on a Windows computer.

  python setup.py            install everything that is missing (safe to run again)
  python setup.py --sounds   also download the sound effects and music in tools/sound_list.json
  python setup.py --blender  also install portable Blender (3D videos, 400 MB)
  python setup.py --check    only test what is installed

Needs Python 3.12, Git, Node.js, FFmpeg and Chrome first: see SETUP.md.
Uses only the standard library.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / "tools"
VENV_PY = TOOLS / ".venv" / "Scripts" / "python.exe"
HF = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/"
MODELS = {
    "ggml-large-v3-turbo-q5_0.bin": "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2",
    "ggml-base.bin": "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe",
}
BLENDER = "https://download.blender.org/release/Blender5.2/blender-5.2.4-windows-x64.zip"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
FOLDERS = ["raw-videos", "references", "inspirations", "assets/music", "assets/sfx",
           "assets/images", "assets/fonts", "projects", "exports", "tools/.keys"]


def run(cmd, cwd=ROOT, **kw):
    return subprocess.run([str(c) for c in cmd], cwd=cwd, **kw)


def quiet(cmd, cwd=ROOT, timeout=300):
    try:
        r = run(cmd, cwd, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout)
        return r.returncode == 0, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)


def fetch(url, dest):
    """Download to a .part file, continuing it if an earlier try stopped."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    run(["curl.exe", "-sSL", "--fail", "--retry", "5", "-C", "-", "-o", part, url], check=True)
    return part


def install_python():
    if not VENV_PY.is_file():
        run([sys.executable, "-m", "venv", TOOLS / ".venv"], check=True)
    run([VENV_PY, "-m", "pip", "install", "-q", "--disable-pip-version-check",
         "-r", ROOT / "requirements.txt"], check=True)


def install_models():
    for name, digest in MODELS.items():
        dest = TOOLS / "models" / "whisper" / name
        if dest.is_file():
            continue
        print("   downloading", name)
        part = fetch(HF + name, dest)
        with open(part, "rb") as f:
            good = hashlib.file_digest(f, "sha256").hexdigest() == digest
        if not good:
            part.unlink()
            raise RuntimeError(f"{name}: wrong checksum, run setup again")
        part.replace(dest)


def install_remotion():
    dest = TOOLS / "remotion-starter"
    if not (dest / "package.json").is_file():
        shutil.copytree(TOOLS / "remotion-starter-src", dest, dirs_exist_ok=True)
    (dest / "public").mkdir(exist_ok=True)
    if not (dest / "node_modules" / "remotion").is_dir():
        run([shutil.which("npm"), "ci", "--no-audit", "--no-fund"], dest, check=True)


def install_skills():
    if all((ROOT / ".claude/skills" / s / "SKILL.md").is_file() for s in ("hyperframes", "remotion-best-practices")):
        return
    lock = ROOT / "skills-lock.json"
    before = lock.read_bytes()
    ok, out = quiet([shutil.which("npx"), "--yes", "skills", "install", "--copy", "-a", "claude-code"], timeout=600)
    lock.write_bytes(before)
    if not ok:
        raise RuntimeError(out[-400:])


def install_sounds():
    todo = [s for s in json.loads((TOOLS / "sound_list.json").read_text(encoding="utf-8"))
            if not (ROOT / "assets" / s["kind"] / s["file"]).is_file()]
    failed = []
    for s in todo:
        ok, out = quiet([VENV_PY, TOOLS / "audio_search.py", "download", s["id"], "--to", ROOT / "assets" / s["kind"]])
        if not ok:
            failed.append(s["file"])
        time.sleep(3.2)  # Openverse allows 20 requests a minute
    print(f"   {len(todo) - len(failed)} of {len(todo)} missing sounds downloaded")
    if failed:
        raise RuntimeError("not downloaded: " + ", ".join(failed))


def install_blender():
    dest = TOOLS / "blender"
    if (dest / "blender.exe").is_file():
        return
    if dest.exists():
        raise RuntimeError(f"{dest} exists without blender.exe: look at it first")
    part = fetch(BLENDER, TOOLS / ".cache" / BLENDER.rsplit("/", 1)[1])
    with tempfile.TemporaryDirectory(dir=TOOLS) as tmp:
        with zipfile.ZipFile(part) as z:
            z.extractall(tmp)
        shutil.move(str(next(Path(tmp).iterdir())), str(dest))
    part.unlink()


def check():
    """Test each part for real. Returns the number of failed parts."""
    results = []

    def add(name, ok, note=""):
        results.append(bool(ok))
        print(f"  {'OK  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""))

    for prog in ("git", "node", "npm", "ffmpeg", "ffprobe"):
        add(prog, shutil.which(prog))
    add("Chrome", CHROME.is_file(), "Remotion renders with it")
    npx = shutil.which("npx") or "npx"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        ok, out = quiet(["ffmpeg", "-hide_banner", "-filters"])
        add("ffmpeg can transcribe", ok and " whisper " in out, "install the Gyan full build")
        ok, _ = quiet(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:d=1",
                       "-c:v", "h264_qsv", "-f", "null", "-"])
        print(f"  INFO Intel Quick Sync: {'works' if ok else 'not on this computer, x264 is used'}")
        ok, out = quiet([VENV_PY, "-c", "import numpy, scipy.ndimage, PIL.Image, edge_tts, yt_dlp"])
        add("Python packages", ok, out[-200:])
        scripts = [s for s in sorted(TOOLS.glob("*.py")) if s.name not in ("ffcommon.py", "polyhaven_get.py")]
        with ThreadPoolExecutor(4) as pool:
            for script, (ok, out) in zip(scripts, pool.map(lambda s: quiet([VENV_PY, s, "--help"]), scripts)):
                add(f"tools/{script.name}", ok, out[-200:])
        voice = tmp / "voice.mp3"
        for wait in (0, 3, 6):  # the free voice service sometimes answers with nothing
            time.sleep(wait)
            ok, out = quiet([VENV_PY, "-m", "edge_tts", "--voice", "hi-IN-MadhurNeural",
                             "--text", "Namaste, yeh awaaz ka ek chhota sa test hai.", "--write-media", voice])
            if ok:
                break
        add("Hindi AI voice", ok and voice.stat().st_size > 1000, out[-200:])
        for name in MODELS:
            add(name, (TOOLS / "models" / "whisper" / name).is_file())
        ok, out = quiet([VENV_PY, TOOLS / "transcribe.py", voice, "--format", "text",
                         "--language", "hi", "--model", "base", "--out", tmp], timeout=600)
        add("transcript of that voice", ok and any(tmp.glob("*.txt")), out[-200:])
        still = tmp / "still.png"
        ok, out = quiet([npx, "remotion", "still", "src/index.ts", "MyComp", still], TOOLS / "remotion-starter", 600)
        add("Remotion render", ok and still.is_file(), out[-300:])
        ok, out = quiet([npx, "--yes", "hyperframes@0.9.26", "--version"], TOOLS / "hyperframes-starter", 600)
        add("HyperFrames", ok, out[-300:])
    for skill in ("hyperframes", "remotion-best-practices", "style-hindi-kahani", "style-reference-short"):
        add(f"skill {skill}", (ROOT / ".claude/skills" / skill / "SKILL.md").is_file())
    add("Hindi font (Nirmala)", any(Path(os.environ["WINDIR"], "Fonts").glob("Nirmala*")))
    if (TOOLS / "blender").exists():
        add("Blender", quiet([TOOLS / "blender" / "blender.exe", "--version"])[0])
    bad = results.count(False)
    print(f"\n{len(results) - bad} OK, {bad} FAIL")
    return bad


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="only test, install nothing")
    ap.add_argument("--sounds", action="store_true", help="also download the listed sounds and music")
    ap.add_argument("--blender", action="store_true", help="also install Blender")
    a = ap.parse_args()
    if a.check:
        return 1 if check() else 0
    missing = [p for p in ("git", "node", "npm", "npx", "ffmpeg") if not shutil.which(p)]
    if missing or sys.version_info < (3, 12):
        print("Install these first (SETUP.md, step 1):", ", ".join(missing) or "Python 3.12")
        return 1
    for d in FOLDERS:
        (ROOT / d).mkdir(parents=True, exist_ok=True)
    def python_and_sounds():  # the sound downloader needs the Python environment
        install_python()
        if a.sounds:
            install_sounds()

    steps = [("Python packages" + (" and sounds" if a.sounds else ""), python_and_sounds),
             ("Speech models (700 MB)", install_models),
             ("Remotion", install_remotion), ("Official skills", install_skills)]
    if a.blender:
        steps.append(("Blender", install_blender))
    failed = []

    def attempt(name, step):
        print("start ", name)
        try:
            step()
            print("done  ", name)
        except Exception as e:  # keep going, so one failure doesn't hide the rest
            failed.append(name)
            print("FAIL  ", name, "-", e)

    # Mostly waiting for downloads, so the parts run side by side.
    with ThreadPoolExecutor() as pool:
        for name, step in steps:
            pool.submit(attempt, name, step)
    if failed:
        print("\nNot finished:", ", ".join(failed))
    print("\n== Check")
    return 1 if check() or failed else 0


if __name__ == "__main__":
    sys.exit(main())
