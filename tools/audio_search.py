"""Search and download sound effects and music through the Openverse API.

Sound effects come from Freesound and music from Jamendo and Wikimedia Commons,
all indexed by Openverse. No account or API key is needed.

Examples:
  python audio_search.py search sfx "whoosh" --max-seconds 3
  python audio_search.py search music "calm piano" --limit 5
  python audio_search.py download <id> --to "assets/sfx"

Every download gets a .license.json file beside it with the credit details.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.openverse.org/v1/audio/"
HEADERS = {"User-Agent": "video-editing-workspace/1.0", "Accept": "*/*"}
MAX_BYTES = 200 * 1024 * 1024
SOURCES = {"sfx": "freesound", "music": "jamendo,wikimedia_audio"}
# Commercial use and editing allowed, and the finished video keeps your own terms.
# Excludes NC (non-commercial), ND (no edits) and SA (the video must share alike).
VIDEO_SAFE_LICENSES = "cc0,pdm,by"
EXTENSIONS = {"mp3": "mp3", "mp32": "mp3", "mpeg": "mp3", "wav": "wav", "x-wav": "wav",
              "ogg": "ogg", "oga": "ogg", "flac": "flac", "x-flac": "flac",
              "m4a": "m4a", "mp4": "m4a", "opus": "opus"}


def fetch_json(url):
    request = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 429:
            sys.exit("Openverse rate limit reached (20 per minute, 200 per day). Try again later.")
        sys.exit(f"Openverse returned HTTP {error.code}: {error.read()[:300].decode('utf-8', 'replace')}")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach Openverse: {error.reason}")


def search(args):
    params = {"q": args.query, "source": SOURCES[args.kind], "page_size": 20}
    if args.kind == "music":
        params["category"] = "music"
    if not args.any_license:
        params["license"] = args.license or VIDEO_SAFE_LICENSES
    data = fetch_json(API + "?" + urllib.parse.urlencode(params))

    shown = 0
    for item in data.get("results", []):
        seconds = (item.get("duration") or 0) / 1000
        if args.max_seconds and (not seconds or seconds > args.max_seconds):
            continue
        print(f"{item['id']}  {seconds:6.1f}s  {item.get('license', '?'):8} "
              f"{item.get('source', '?'):16} {item.get('title', '')} - {item.get('creator', 'unknown')}")
        shown += 1
        if shown >= args.limit:
            break
    if not shown:
        print("No results. Try a broader search term.")


def choose_extension(content_type, filetype):
    subtype = (content_type or "").split(";")[0].split("/")[-1].strip().lower()
    return EXTENSIONS.get(subtype) or EXTENSIONS.get((filetype or "").lower())


def download(args):
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", args.id):
        sys.exit("That doesn't look like an Openverse id. Copy it from the search results.")
    item = fetch_json(f"{API}{args.id}/")
    url = item.get("url") or ""
    if not url.startswith("https://"):
        sys.exit(f"Refusing a non-https download link: {url}")

    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=120) as response:
        content_type = response.headers.get("Content-Type", "")
        extension = choose_extension(content_type, item.get("filetype"))
        if not extension or (content_type and not re.match(r"(audio/|application/octet-stream)", content_type)):
            sys.exit(f"Not an audio file (Content-Type: {content_type or 'none'}). Nothing saved.")
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        sys.exit("File is over 200 MB. Nothing saved.")

    folder = Path(args.to)
    folder.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", (item.get("title") or "audio").lower()).strip("-")[:60] or "audio"
    target = folder / f"{slug}_{args.id[:8]}.{extension}"
    target.write_bytes(body)

    license_info = {key: item.get(key) for key in (
        "title", "creator", "creator_url", "license", "license_version", "license_url",
        "foreign_landing_url", "source", "attribution", "id")}
    license_info["downloaded_from"] = url
    license_path = target.parent / (target.name + ".license.json")
    license_path.write_text(json.dumps(license_info, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Saved:   {target}")
    print(f"License: {item.get('license')} {item.get('license_version') or ''}".rstrip())
    print(f"Credit:  {item.get('attribution')}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    find = commands.add_parser("search", help="find sounds")
    find.add_argument("kind", choices=["sfx", "music"])
    find.add_argument("query")
    find.add_argument("--limit", type=int, default=10)
    find.add_argument("--max-seconds", type=float, help="skip anything longer than this")
    find.add_argument("--license", help=f"exact licenses (default: {VIDEO_SAFE_LICENSES})")
    find.add_argument("--any-license", action="store_true",
                      help="turn off the license filter, including NC and ND licenses")
    find.set_defaults(run=search)

    get = commands.add_parser("download", help="download one result by id")
    get.add_argument("id")
    get.add_argument("--to", required=True, help="destination folder")
    get.set_defaults(run=download)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
