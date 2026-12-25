"""Search and download free stock video for b-roll.

  python broll_search.py search "<words>" --orientation portrait
  python broll_search.py search "<words>" --source pexels
  python broll_search.py download <id> --to "<project>\\broll"

Sources:
  commons   Wikimedia Commons. No account or key. Only CC0, public domain and CC BY results are shown.
  pexels    Pexels. Free, but needs your own API key in the PEXELS_API_KEY environment variable
            or in tools\\.keys\\pexels.txt. Get one at https://www.pexels.com/api/

Every download gets a .license.json file beside it. CC BY clips must be credited.
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HEADERS = {"User-Agent": "video-editing-workspace/1.0"}
MAX_BYTES = 400 * 1024 * 1024
COMMONS = "https://commons.wikimedia.org/w/api.php"
PEXELS = "https://api.pexels.com/videos/"
KEY_FILE = Path(__file__).resolve().parent / ".keys" / "pexels.txt"
# Commercial use and editing allowed, and the finished video keeps your own terms.
SAFE_LICENSE = re.compile(r"^(cc0|pd|cc-by-\d)", re.I)
COMMONS_FIELDS = "url|size|mime|extmetadata"


def fetch_json(url, extra=None):
    request = urllib.request.Request(url, headers={**HEADERS, **(extra or {})})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code in (401, 403) and "pexels" in url:
            sys.exit("Pexels rejected the API key. Check the key and try again.")
        if error.code == 429:
            sys.exit("Rate limit reached. Try again later.")
        sys.exit(f"The server returned HTTP {error.code}: {error.read()[:300].decode('utf-8', 'replace')}")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach the server: {error.reason}")


def pexels_key():
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key and KEY_FILE.exists():
        key = KEY_FILE.read_text(encoding="utf-8").strip()
    if not key:
        sys.exit("Pexels needs a free API key. Get one at https://www.pexels.com/api/ and save it as the only "
                 f"line of {KEY_FILE}, or use --source commons, which needs no key.")
    return {"Authorization": key}


def plain(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", str(text or "")))).strip()


def commons_pages(params):
    query = {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": COMMONS_FIELDS, **params}
    pages = fetch_json(COMMONS + "?" + urllib.parse.urlencode(query)).get("query", {}).get("pages", {})
    found = []
    for page in sorted(pages.values(), key=lambda item: item.get("index", 0)):
        details = (page.get("imageinfo") or [{}])[0]
        meta = {key: plain(value.get("value")) for key, value in (details.get("extmetadata") or {}).items()}
        found.append({
            "id": f"commons:{page.get('pageid')}",
            "title": re.sub(r"^File:|\.\w+$", "", page.get("title", "")),
            "creator": meta.get("Artist") or "unknown",
            "license": meta.get("License") or "",
            "license_name": meta.get("LicenseShortName") or "",
            "license_url": meta.get("LicenseUrl") or "",
            "width": details.get("width") or 0,
            "height": details.get("height") or 0,
            "seconds": details.get("duration") or 0,
            "mime": details.get("mime") or "",
            "url": details.get("url") or "",
            "page": details.get("descriptionurl") or "",
        })
    return found


def right_shape(item, orientation):
    if orientation == "any" or not item["width"]:
        return True
    return (item["height"] > item["width"]) == (orientation == "portrait")


def search(args):
    if args.source == "pexels":
        params = {"query": args.query, "per_page": 40}
        if args.orientation != "any":
            params["orientation"] = args.orientation
        data = fetch_json(PEXELS + "search?" + urllib.parse.urlencode(params), pexels_key())
        items = [{"id": f"pexels:{video['id']}", "title": video.get("url", "").rstrip("/").split("/")[-1],
                  "creator": (video.get("user") or {}).get("name", "unknown"), "license_name": "Pexels",
                  "width": video.get("width") or 0, "height": video.get("height") or 0,
                  "seconds": video.get("duration") or 0} for video in data.get("videos", [])]
    else:
        items = commons_pages({"generator": "search", "gsrnamespace": 6, "gsrlimit": 50,
                               "gsrsearch": f"{args.query} filetype:video"})
        items = [item for item in items if item["mime"].startswith("video/")
                 and (args.any_license or SAFE_LICENSE.match(item["license"]))]

    shown = 0
    for item in items:
        if not right_shape(item, args.orientation):
            continue
        if args.max_seconds and (not item["seconds"] or item["seconds"] > args.max_seconds):
            continue
        print(f"{item['id']:20} {item['seconds']:6.1f}s  {item['width']}x{item['height']:<5} "
              f"{item['license_name']:14} {item['title'][:50]} - {item['creator'][:30]}")
        shown += 1
        if shown >= args.limit:
            break
    if not shown:
        print("No results. Try broader words, --orientation any, or the other source.")


def save(url, folder, name, extension, license_info):
    if not url.startswith("https://"):
        sys.exit(f"Refusing a non-https download link: {url}")
    request = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            content_type = response.headers.get("Content-Type", "")
            if content_type and not re.match(r"(video/|application/(ogg|octet-stream))", content_type):
                sys.exit(f"Not a video file (Content-Type: {content_type}). Nothing saved.")
            body = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as error:
        if error.code == 429:
            sys.exit("The server is limiting downloads right now. Wait a minute and try again. Nothing saved.")
        sys.exit(f"The download failed with HTTP {error.code}. Nothing saved.")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach the server: {error.reason}. Nothing saved.")
    if len(body) > MAX_BYTES:
        sys.exit("File is over 400 MB. Nothing saved.")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{name}.{extension}"
    target.write_bytes(body)
    license_info["downloaded_from"] = url
    (folder / (target.name + ".license.json")).write_text(
        json.dumps(license_info, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved:   {target} ({len(body) / 1_048_576:.1f} MB)")
    print(f"License: {license_info['license']}")
    print(f"Credit:  {license_info['attribution']}")


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "clip"


def download(args):
    source, _, number = args.id.partition(":")
    if source not in ("commons", "pexels") or not number.isdigit():
        sys.exit("That doesn't look like an id from the search results, such as commons:12345.")
    folder = Path(args.to)
    if source == "commons":
        items = commons_pages({"pageids": number})
        if not items or not items[0]["url"]:
            sys.exit("Wikimedia Commons has no file with that id.")
        item = items[0]
        if not SAFE_LICENSE.match(item["license"]) and not args.any_license:
            sys.exit(f"This clip's license is {item['license_name'] or 'unknown'}, which may not allow commercial "
                     "use or editing. Nothing saved.")
        info = {"title": item["title"], "creator": item["creator"], "license": item["license_name"],
                "license_url": item["license_url"], "source": "wikimedia_commons", "source_page": item["page"],
                "id": args.id,
                "attribution": f"\"{item['title']}\" by {item['creator']}, {item['license_name']}, "
                               "via Wikimedia Commons."}
        extension = Path(urllib.parse.urlparse(item["url"]).path).suffix.lstrip(".").lower() or "webm"
        save(item["url"], folder, f"{slug(item['title'])}_{number}", extension, info)
    else:
        video = fetch_json(f"{PEXELS}videos/{number}", pexels_key())
        files = [item for item in video.get("video_files", []) if item.get("file_type") == "video/mp4"]
        if not files:
            sys.exit("Pexels has no MP4 file for that id.")
        # The largest file whose short side is at most 1080, so a 4K original isn't downloaded for nothing.
        fits = [item for item in files if min(item.get("width") or 0, item.get("height") or 0) <= 1080]
        best = max(fits or files, key=lambda item: (item.get("width") or 0) * (item.get("height") or 0))
        creator = (video.get("user") or {}).get("name", "unknown")
        info = {"title": video.get("url", ""), "creator": creator, "license": "Pexels License",
                "license_url": "https://www.pexels.com/license/", "source": "pexels",
                "source_page": video.get("url", ""), "id": args.id,
                "attribution": f"Video by {creator} on Pexels. Credit is optional under the Pexels License."}
        name = slug(video.get("url", "").rstrip("/").split("/")[-1])
        save(best["link"], folder, f"{name}_{number}", "mp4", info)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    find = commands.add_parser("search", help="find clips")
    find.add_argument("query")
    find.add_argument("--source", choices=["commons", "pexels"], default="commons")
    find.add_argument("--orientation", choices=["portrait", "landscape", "any"], default="any")
    find.add_argument("--limit", type=int, default=10)
    find.add_argument("--max-seconds", type=float, help="skip anything longer than this")
    find.add_argument("--any-license", action="store_true",
                      help="commons only: also show NC, ND and SA licenses")
    find.set_defaults(run=search)

    get = commands.add_parser("download", help="download one result by id")
    get.add_argument("id")
    get.add_argument("--to", required=True, help="destination folder")
    get.add_argument("--any-license", action="store_true", help="commons only: allow NC, ND and SA licenses")
    get.set_defaults(run=download)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
