"""Build a vertical HyperFrames short from a JSON spec: a talking head, panels and captions.

  python build_short.py "<project>/edit/short.json"

Writes index.html and compositions/ beside the spec. See skills/vertical-short/ for the format and an example.
Spec paths such as assets/speaker.mp4 are relative to the spec's folder.
"""
import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

W, H = 1080, 1920
COLORS = {"accent": "#E8C37A", "mint": "#2EF2B0", "green": "#3CF03C"}
# scale at the start of a shot, scale at the end, and where the head lands on screen (y)
SPEAKER = {"anchor_y": 640, "split": [1.05, 1.08, 1290], "face": [1.70, 1.78, 588], "full": [1.05, 1.05, 1290]}
CAPTION_Y = {"split": 960, "face": 1344, "full": 1670, "ui": 1190}
PANEL_TYPES = ("wordmark", "growth", "bars", "tiles", "code", "table", "pills", "hub", "search", "stat", "image", "html")
CHECK = ('<svg viewBox="0 0 100 100" width="96" height="96"><path d="M22 53 L43 73 L79 30" fill="none" '
         'stroke="#0b0b0b" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/></svg>')
DOTS = '<i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i>'


def fail(message):
    sys.exit(f"Spec error: {message}")


def esc(text):
    return html.escape(str(text), quote=False)


def markup(line):
    """*mint*, !green!, ~serif~ inside a caption or wordmark."""
    out = esc(line)
    out = re.sub(r"\*(.+?)\*", r'<span class="m">\1</span>', out)
    out = re.sub(r"!(.+?)!", r'<span class="g">\1</span>', out)
    return re.sub(r"~(.+?)~", r'<span class="s">\1</span>', out)


class Panels:
    """Each panel type is a method taking the panel spec, a unique id prefix and the layout."""

    def __init__(self, colors):
        self.c = colors
        self.js = []

    def pop(self, sel, t, dur=0.2):
        self.js.append(f'tl.fromTo("{sel}",{{scale:.6,opacity:0}},{{scale:1,opacity:1,duration:{dur},ease:"back.out(2.2)"}},{t});')

    def appear(self, sel, t, dur=0.14):
        self.js.append(f'tl.fromTo("{sel}",{{opacity:0,y:18}},{{opacity:1,y:0,duration:{dur},ease:"power2.out"}},{t});')

    def lit(self, sel, t):
        self.js.append(f'tl.fromTo("{sel}",{{borderColor:"#2c2e31",color:"#8d9094"}},{{borderColor:"{self.c["accent"]}",color:"#ffffff",duration:.1}},{t});')

    def typed(self, sel, t, dur=0.45):
        self.js.append(f'tl.fromTo("{sel}",{{clipPath:"inset(0 100% 0 0)"}},{{clipPath:"inset(0 0% 0 0)",duration:{dur},ease:"steps(16)"}},{t});')

    def push(self, sel, t0, t1, a=1, b=1.04):
        self.js.append(f'tl.fromTo("{sel}",{{scale:{a}}},{{scale:{b},duration:{round(t1 - t0, 3)},ease:"none"}},{t0});')

    @staticmethod
    def top(mode, split, full):
        return split if mode == "split" else full

    def wordmark(self, p, pid, mode):
        height = 960 if mode == "split" else H
        self.pop(f"#{pid}w", p["start"], 0.22)
        return (f'<div class="spot" style="height:{height}px"></div>'
                f'<div class="ctr" style="top:0;height:{height}px"><div id="{pid}w" class="word">{markup(p["text"])}</div></div>')

    def growth(self, p, pid, mode):
        self.js.append(f'tl.fromTo("#{pid}l",{{strokeDashoffset:1.02}},{{strokeDashoffset:0,duration:1.5,ease:"power1.inOut"}},{round(p["start"] + 0.05, 3)});')
        top = self.top(mode, 0, 300)
        grid = "".join(f'<line x1="72" x2="1008" y1="{y}" y2="{y}" stroke="#26282b" stroke-width="2"/>' for y in (260, 420, 580, 740))
        return (f'<div class="label" style="top:{top + 96}px;left:72px">{esc(p.get("label", ""))}</div>'
                f'<svg class="abs" style="top:{top}px" width="1080" height="960" viewBox="0 0 1080 960">{grid}'
                f'<path id="{pid}l" d="M72 760 C260 720 340 640 480 600 S760 420 1008 200" fill="none" stroke="{self.c["mint"]}" '
                'stroke-width="14" stroke-linecap="round" pathLength="1" stroke-dasharray="1 2" stroke-dashoffset="1.02"/></svg>')

    def bars(self, p, pid, mode):
        values = p.get("values", [0.25, 0.4, 0.55, 0.75, 1])
        bottom = self.top(mode, 1050, 500)
        out = "".join(f'<div class="b"><div id="{pid}b{i}" class="bi" style="height:{int(v * 650)}px"></div></div>' for i, v in enumerate(values))
        for i in range(len(values)):
            self.js.append(f'tl.fromTo("#{pid}b{i}",{{scaleY:0}},{{scaleY:1,duration:.32,ease:"power3.out"}},{round(p["start"] + 0.05 + i * 0.3, 2)});')
        return f'<div class="bars" style="bottom:{bottom}px">{out}</div>'

    def tiles(self, p, pid, mode):
        items = p["items"]
        if not 1 <= len(items) <= 4:
            fail("tiles takes 1 to 4 items")
        out = ""
        for i, item in enumerate(items):
            pic = f'<img src="{esc(item["image"])}" alt="" style="width:170px;height:170px;object-fit:contain">' if item.get("image") else ""
            out += f'<div id="{pid}t{i}" class="tile">{pic}<b>{esc(item["label"])}</b></div>'
            self.lit(f"#{pid}t{i}", item.get("at", p["start"]))
        top, height = self.top(mode, 80, 300), self.top(mode, 800, 1000)
        return f'<div class="grid" style="top:{top}px;height:{height}px">{out}</div>'

    def code(self, p, pid, mode):
        rows = ""
        for i, line in enumerate(p["lines"]):
            rows += f'<div id="{pid}c{i}"><span class="k">{esc(line["key"])}</span>: <span class="v">{esc(line["value"])}</span></div>'
            self.typed(f"#{pid}c{i}", line.get("at", round(p["start"] + 0.15 + i * 0.6, 2)))
        top, height = self.top(mode, 120, 520), self.top(mode, 720, 620)
        self.push(f"#{pid}w", p["start"], p["end"])
        return (f'<div id="{pid}w" class="win" style="top:{top}px;height:{height}px"><div class="bar">{DOTS}<span>{esc(p.get("title", ""))}</span></div>'
                f'<div class="code">{rows}</div></div>')

    def table(self, p, pid, mode):
        rows = ""
        for i, row in enumerate(p["rows"]):
            rows += f'<div id="{pid}r{i}" class="tr"><span>{esc(row["left"])}</span><span class="v">{esc(row.get("right", ""))}</span></div>'
            self.appear(f"#{pid}r{i}", row.get("at", round(p["start"] + 0.05 + i * 0.28, 2)))
        top, height = self.top(mode, 70, 300), self.top(mode, 820, 900)
        return (f'<div class="win" style="top:{top}px;height:{height}px"><div class="bar">{DOTS}<span>{esc(p.get("title", ""))}</span></div>'
                f'<div class="code tbl">{rows}</div></div>')

    def pills(self, p, pid, mode):
        out = ""
        for i, item in enumerate(p["items"]):
            out += f'<div id="{pid}p{i}" class="pill">{esc(item["label"])}</div>'
            self.lit(f"#{pid}p{i}", item.get("at", p["start"]))
        height = self.top(mode, 960, 1500)
        return f'<div class="ctr" style="top:0;height:{height}px"><div class="pills">{out}</div></div>'

    def hub(self, p, pid, mode):
        nodes = p["nodes"]
        if not 2 <= len(nodes) <= 3:
            fail("hub takes 2 or 3 nodes")
        y = self.top(mode, 120, 520)
        width = (980 - 30 * (len(nodes) - 1)) / len(nodes)
        centers = [round(50 + width / 2 + i * (width + 30)) for i in range(len(nodes))]
        wires = f"M540 {y + 180} V{y + 340} " + " ".join(f"M540 {y + 340} H{x} V{y + 460}" for x in centers)
        out = ""
        for i, node in enumerate(nodes):
            out += f'<div id="{pid}n{i}" class="mk">{esc(node["label"])}</div>'
            self.lit(f"#{pid}n{i}", node.get("at", p["start"]))
        return (f'<div class="hub" style="top:{y}px">{esc(p["center"])}</div>'
                f'<svg class="abs" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><path d="{wires}" fill="none" stroke="#3b3e42" stroke-width="5"/></svg>'
                f'<div class="mks" style="top:{y + 460}px">{out}</div>')

    def search(self, p, pid, mode):
        y = self.top(mode, 100, 420)
        self.typed(f"#{pid}q", round(p["start"] + 0.03, 3), 0.3)
        rows = "".join(
            f'<div class="res{" on" if i == 0 else ""}"><b>{esc(r["title"])}</b><span>{esc(r.get("url", ""))}</span></div>'
            for i, r in enumerate(p["results"]))
        return (f'<div class="search" style="top:{y}px"><span id="{pid}q">{esc(p["query"])}</span></div>'
                f'<div class="results" style="top:{y + 220}px">{rows}</div>')

    def stat(self, p, pid, mode):
        self.pop(f"#{pid}v", p["start"], 0.25)
        height = self.top(mode, 960, 1500)
        return (f'<div class="ctr" style="top:0;height:{height}px"><div class="stat"><div id="{pid}v" class="sv">{markup(p["value"])}</div>'
                f'<div class="sl">{esc(p.get("label", ""))}</div></div></div>')

    def image(self, p, pid, mode):
        height = self.top(mode, 960, 1500)
        self.pop(f"#{pid}i", p["start"], 0.22)
        self.push(f"#{pid}f", p["start"], p["end"])
        return (f'<div id="{pid}f" class="ctr" style="top:0;height:{height}px"><img id="{pid}i" src="{esc(p["src"])}" alt="" '
                f'style="max-width:940px;max-height:{height - 120}px;object-fit:contain"></div>')

    def html(self, p, pid, mode):
        self.js.extend(p.get("js", []))
        return p["html"]


def css(c):
    return f"""
#root {{ position: absolute; inset: 0; font-family: Montserrat, sans-serif; }}
.stage {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; z-index: 10; }}
.bg {{ position: absolute; left: 0; top: 0; width: {W}px; background: radial-gradient(ellipse at 50% 42%, #24201a 0%, #0d0e0f 72%); overflow: hidden; }}
.ctr {{ position: absolute; left: 0; width: {W}px; display: flex; align-items: center; justify-content: center; }}
.abs {{ position: absolute; left: 0; top: 0; }}
.label {{ position: absolute; color: #9b9ea3; font: 700 40px Montserrat; letter-spacing: .08em; }}
.sticker {{ position: absolute; left: 465px; top: 738px; width: 150px; height: 150px; border-radius: 34px; background: {c["green"]}; display: flex; align-items: center; justify-content: center; box-shadow: 0 0 60px rgba(60,240,60,.55); }}
.spot {{ position: absolute; left: 0; top: 0; width: {W}px; background: radial-gradient(ellipse at 50% 50%, #d6d7d5 0%, #8b8c89 58%, #2a2b29 100%); }}
.word {{ font: 900 84px Montserrat; color: #111; letter-spacing: -.01em; }}
.word .m, .word .g {{ color: #075c43; }}
.grid {{ position: absolute; left: 72px; width: 936px; display: grid; grid-template-columns: 1fr 1fr; grid-auto-rows: 1fr; gap: 28px; }}
.tile {{ border: 4px solid #2c2e31; border-radius: 30px; background: #17191b; color: #8d9094; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 22px; font: 800 42px Montserrat; text-align: center; }}
.bars {{ position: absolute; left: 110px; width: 860px; height: 690px; display: flex; align-items: flex-end; gap: 40px; }}
.b {{ flex: 1; display: flex; align-items: flex-end; }}
.bi {{ width: 100%; background: linear-gradient(180deg, {c["accent"]}, #8f6d2c); border-radius: 18px 18px 0 0; transform-origin: bottom; }}
.win {{ position: absolute; left: 54px; right: 54px; background: #17191b; border: 2px solid #2c2e31; border-radius: 30px; overflow: hidden; color: #eee; }}
.bar {{ position: relative; z-index: 2; height: 76px; display: flex; align-items: center; gap: 14px; padding: 0 28px; background: #1f2124; color: #b8bbc0; font: 500 32px "JetBrains Mono"; }}
.bar i {{ width: 20px; height: 20px; border-radius: 50%; display: block; }}
.bar span {{ margin-left: 14px; }}
.code {{ padding: 44px; font: 500 40px/1.75 "JetBrains Mono"; }}
.k {{ color: #c49df2; }} .v {{ color: #e9a48d; }}
.tbl {{ padding-top: 30px; }}
.tr {{ display: flex; justify-content: space-between; border-bottom: 2px solid #2a2c2f; padding: 18px 0; font-size: 38px; }}
.pills {{ width: 900px; display: flex; flex-direction: column; gap: 40px; }}
.pill {{ height: 200px; border: 4px solid #2c2e31; border-radius: 30px; background: #17191b; color: #8d9094; display: flex; align-items: center; justify-content: center; font: 800 62px Montserrat; text-align: center; }}
.hub {{ position: absolute; left: 290px; width: 500px; height: 180px; border-radius: 30px; background: {c["accent"]}; color: #181510; display: flex; align-items: center; justify-content: center; font: 800 46px Montserrat; text-align: center; }}
.mks {{ position: absolute; left: 50px; width: 980px; display: flex; gap: 30px; }}
.mk {{ flex: 1; min-width: 0; height: 210px; border: 4px solid #2c2e31; border-radius: 30px; background: #17191b; color: #8d9094; display: flex; align-items: center; justify-content: center; font: 800 54px Montserrat; text-align: center; }}
.search {{ position: absolute; left: 60px; width: 960px; height: 150px; border-radius: 75px; background: #fff; color: #1a1a1a; display: flex; align-items: center; padding: 0 60px; font: 600 54px Inter; }}
.results {{ position: absolute; left: 60px; width: 960px; }}
.res {{ background: #17191b; border: 3px solid #2c2e31; border-radius: 26px; padding: 30px 40px; margin-bottom: 26px; color: #8d9094; }}
.res.on {{ border-color: {c["mint"]}; color: #fff; }}
.res b {{ display: block; font: 800 48px Montserrat; }}
.res span {{ font: 500 34px "JetBrains Mono"; }}
.stat {{ text-align: center; }}
.sv {{ font: 900 220px/1 Montserrat; color: #fff; }}
.sv .m {{ color: {c["mint"]}; }} .sv .g {{ color: {c["green"]}; }}
.sl {{ margin-top: 30px; color: #b8bbc0; font: 800 54px Montserrat; }}
"""


def sub_composition(name, style, body, script, dur):
    return (f"<template>\n<style>{style}</style>\n"
            f'<div id="root" data-composition-id="{name}" data-width="{W}" data-height="{H}" data-duration="{dur}">\n{body}\n</div>\n'
            f'<script>\nconst tl = gsap.timeline({{ paused: true }});\n{script}\ntl.set({{}},{{}},{dur});\n'
            f'window.__timelines["{name}"] = tl;\n</script>\n</template>\n')


def segment_at(segments, t):
    current = segments[0]
    for s in segments:
        if s["t"] <= t + 1e-6:
            current = s
    return current


def check_asset(folder, path):
    if not (folder / path).is_file():
        fail(f"file not found: {folder / path}")


def media_seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True)
    return float(out.stdout.strip()) if out.returncode == 0 and out.stdout.strip() else None


def build(spec, folder):
    dur = spec["duration"]
    colors = {**COLORS, **spec.get("colors", {})}
    speaker = {**SPEAKER, **spec.get("speaker", {})}
    segments, caps, warnings = spec["segments"], spec["captions"], []

    check_asset(folder, spec["video"])
    if spec.get("audio"):
        check_asset(folder, spec["audio"])
    seconds = media_seconds(folder / spec["video"])
    if seconds is not None and seconds < dur - 0.1:
        warnings.append(f"the video is {seconds:.2f}s but the spec says {dur}s; the picture will run out")
    for name, items in (("segments", [s["t"] for s in segments]), ("captions", [c[0] for c in caps])):
        if items != sorted(items) or len(set(items)) != len(items):
            fail(f"{name} must be in time order with no duplicate times")
        if not items or items[-1] >= dur:
            fail(f"{name} must exist and start before the end of the video ({dur}s)")
    if segments[0]["t"] != 0:
        fail("the first segment must start at 0")
    for s in segments:
        if s["layout"] not in ("split", "face", "full"):
            fail(f"unknown layout {s['layout']!r} at {s['t']}s; use split, face or full")

    def segment_end(s):
        later = [x["t"] for x in segments if x["t"] > s["t"]]
        return later[0] if later else dur

    # ---- panels ----
    builder, stages, spans = Panels(colors), [], []
    for i, p in enumerate(spec.get("panels", [])):
        seg = segment_at(segments, p["start"])
        mode = seg["layout"]
        if mode == "face":
            fail(f"panel at {p['start']}s lands on a full-face segment, which shows no panels")
        p = {**p, "end": p.get("end", segment_end(seg))}
        if not p["start"] < p["end"] <= dur:
            fail(f"panel at {p['start']}s has a bad end time {p['end']}")
        if p["type"] not in PANEL_TYPES:
            fail(f"unknown panel type {p['type']!r}; use one of {', '.join(PANEL_TYPES)}")
        make = getattr(builder, p["type"])
        for path in [p.get("src")] + [x.get("image") for x in p.get("items", [])]:
            if path:
                check_asset(folder, path)
        pid = f"p{i}"
        body = make(p, pid, mode)
        if p.get("sticker_at") is not None:
            builder.pop(f"#{pid}s", p["sticker_at"], 0.22)
            body += f'<div id="{pid}s" class="sticker">{CHECK}</div>'
        backdrop = "" if p["type"] == "wordmark" else f'<div class="bg" style="height:{960 if mode == "split" else H}px"></div>'
        stages.append(f'<div id="{pid}" class="clip stage" data-start="{p["start"]}" data-duration="{round(p["end"] - p["start"], 3)}" '
                      f'data-track-index="1" data-layout-allow-overflow data-layout-allow-overlap data-layout-allow-occlusion '
                      f'data-layout-allow-caption-zone>{backdrop}{body}</div>')
        spans.append((p["start"], p["end"]))

    for s in segments:
        if s["layout"] == "face":
            continue
        start, end = s["t"], segment_end(s)
        covered = sum(max(0, min(b, end) - max(a, start)) for a, b in spans)
        if covered < end - start - 0.05:
            warnings.append(f"{s['layout']} segment at {start}s has no panel for {end - start - covered:.2f}s")

    # ---- captions ----
    caption_html, caption_js = [], []
    for i, (t, text) in enumerate(caps):
        end = caps[i + 1][0] if i + 1 < len(caps) else dur
        seg = segment_at(segments, t)
        y = CAPTION_Y["ui"] if seg["layout"] == "full" and seg.get("ui") else CAPTION_Y[seg["layout"]]
        lines = "".join(f'<div class="l">{markup(x)}</div>' for x in text.split("|"))
        caption_html.append(f'<div id="k{i}" class="clip cap" data-start="{t}" data-duration="{round(end - t, 3)}" data-track-index="2" '
                            f'data-layout-allow-occlusion data-layout-allow-caption-zone style="top:{y}px"><div id="k{i}i" class="in">{lines}</div></div>')
        caption_js.append(f'tl.fromTo("#k{i}i",{{opacity:0,scale:.94}},{{opacity:1,scale:1,duration:.08,ease:"power2.out"}},{t});')
    caption_css = f"""
#root {{ position: absolute; inset: 0; }}
.cap {{ position: absolute; left: 0; width: {W}px; z-index: 30; display: flex; justify-content: center; }}
.in {{ display: flex; flex-direction: column; align-items: center; gap: 8px; margin-top: -44px; }}
.l {{ background: rgba(10,10,12,.82); color: #fff; font: 800 64px/1 {spec.get("caption_font", "Montserrat")}; letter-spacing: .005em; padding: 12px 22px 14px; border-radius: 14px; white-space: nowrap; }}
.m {{ color: {colors["mint"]}; }} .g {{ color: {colors["green"]}; }}
.s {{ font: 800 68px/1 "Playfair Display"; letter-spacing: 0; }}
"""

    # ---- speaker moves ----
    anchor, speaker_js = speaker["anchor_y"], []

    def place(s, scale, y):
        return {"x": round(540 - scale * s.get("x", 540), 2), "y": round(y - scale * anchor, 2), "scale": scale}

    for s in segments:
        s0, s1, y = speaker[s["layout"]]
        a, b = place(s, s0, y), place(s, s1, y)
        speaker_js.append(f'tl.fromTo("#wrap",{json.dumps(a)},{{...{json.dumps(b)},duration:{round(segment_end(s) - s["t"], 3)},ease:"none",immediateRender:false}},{s["t"]});')
    first = segments[0]
    begin = place(first, speaker[first["layout"]][0], speaker[first["layout"]][2])
    speaker_js.insert(0, f'gsap.set("#wrap",{{...{json.dumps(begin)},transformOrigin:"0 0"}});')

    audio_tag = (f'<audio id="mix" class="clip" data-start="0" data-duration="{dur}" data-track-index="3" data-volume="1" src="{esc(spec["audio"])}"></audio>'
                 if spec.get("audio") else "")
    moves = "\n      ".join(speaker_js)
    index = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: #0d0e0f; }}
      #root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; }}
      #wrap {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; z-index: 1; }}
      #speaker {{ width: {W}px; height: {H}px; display: block; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{W}" data-height="{H}">
      <div id="wrap" data-layout-allow-overflow>
        <video id="speaker" class="clip" data-start="0" data-duration="{dur}" data-track-index="0" src="{esc(spec["video"])}" muted playsinline></video>
      </div>
      {audio_tag}
      <div id="panels" data-composition-id="panels" data-composition-src="compositions/panels.html" data-start="0" data-duration="{dur}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:10"></div>
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{dur}" data-track-index="2" data-track-kind="captions" data-width="{W}" data-height="{H}" style="z-index:30"></div>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      {moves}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
    (folder / "compositions").mkdir(exist_ok=True)
    (folder / "index.html").write_text(index, encoding="utf-8")
    panel_css = css(colors) + spec.get("custom_css", "")
    (folder / "compositions" / "panels.html").write_text(
        sub_composition("panels", panel_css, "\n".join(stages), "\n".join(builder.js), dur), encoding="utf-8")
    (folder / "compositions" / "captions.html").write_text(
        sub_composition("captions", caption_css, "\n".join(caption_html), "\n".join(caption_js), dur), encoding="utf-8")
    print(f"{len(segments)} layout segments, {len(stages)} panels, {len(caps)} captions")
    for w in warnings:
        print(f"Warning: {w}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("spec")
    args = parser.parse_args()
    path = Path(args.spec).resolve()
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"File not found: {path}")
    except json.JSONDecodeError as e:
        sys.exit(f"The spec is not valid JSON: {e}")
    try:
        build(spec, path.parent)
    except KeyError as e:
        fail(f"missing field {e}")


if __name__ == "__main__":
    main()
