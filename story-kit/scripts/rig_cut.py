"""Cut rig-pose character images into animation parts.

python rig_cut.py grid <name>      -> scratch grid image to read joint coordinates
python rig_cut.py cut [<name> ...] -> anim/public/rigs/<name>/*.png + rig.json

Spec: script/rigs.json, points in the rig image's pixels (1024x1536).
A part is cut off by a "cut" line (two points, extended a little past each end).
The part is the piece of the figure on the far side of the line that contains its "seed" point.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

PROJ = Path(__file__).resolve().parents[1]
SRC = PROJ / "anim" / "src_images"
OUT = PROJ / "anim" / "public" / "rigs"
SCRATCH = Path(sys.argv[-1]) if len(sys.argv) > 3 and sys.argv[1] == "grid" else None


def read_png(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    w, h = map(int, r.stdout.strip().split(","))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4).copy()


def write_png(p, img):
    h, w = img.shape[:2]
    p.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-i", "-",
                    "-compression_level", "3", str(p)], input=np.ascontiguousarray(img).tobytes(), check=True)


def shift(m, dy, dx):
    o = np.zeros_like(m)
    h, w = m.shape
    o[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return o


def dilate(m, n=1):
    for _ in range(n):
        m = m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)
    return m


def flood(region, seed_mask):
    """All pixels of `region` connected to `seed_mask` (4-connected)."""
    cur = seed_mask & region
    while True:
        nxt = dilate(cur) & region
        # speed up: grow several steps per check
        for _ in range(15):
            nxt = dilate(nxt) & region
        if nxt.sum() == cur.sum():
            return nxt
        cur = nxt


def remove_bg(img):
    rgb = img[..., :3].astype(np.int16)
    mn = rgb.min(-1); mx = rgb.max(-1)
    whiteish = (mn > 225) & (mx - mn < 30)
    border = np.zeros_like(whiteish)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    bg = flood(whiteish, border)
    fg = ~bg
    # soft edge: 2px band outside the figure gets alpha from how dark it is
    band = dilate(fg, 2) & bg
    alpha = np.where(fg, 255, 0).astype(np.float32)
    a_band = np.clip((255 - mn.astype(np.float32)) / 140.0, 0, 1) * 255
    alpha[band] = a_band[band]
    out = img.copy()
    a = alpha / 255.0
    # remove white fringe: un-mix from white
    with np.errstate(divide="ignore", invalid="ignore"):
        for c in range(3):
            ch = img[..., c].astype(np.float32)
            dec = np.where(a > 0.02, (ch - (1 - a) * 255) / np.maximum(a, 0.02), 0)
            out[..., c] = np.where(band, np.clip(dec, 0, 255), ch).astype(np.uint8)
    out[..., 3] = alpha.astype(np.uint8)
    return out


def side_mask(shape, p1, p2, ref):
    """Pixels on the same side of line p1-p2 as point ref."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w]
    (x1, y1), (x2, y2) = p1, p2
    s = (x2 - x1) * (yy - y1) - (y2 - y1) * (xx - x1)
    sr = (x2 - x1) * (ref[1] - y1) - (y2 - y1) * (ref[0] - x1)
    return (s * np.sign(sr)) > 0


def line_mask(shape, p1, p2, thick=2, ext=0.15):
    h, w = shape
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1
    x1e, y1e, x2e, y2e = x1 - dx * ext, y1 - dy * ext, x2 + dx * ext, y2 + dy * ext
    n = int(max(abs(x2e - x1e), abs(y2e - y1e)) * 2) + 2
    m = np.zeros(shape, bool)
    xs = np.linspace(x1e, x2e, n).round().astype(int); ys = np.linspace(y1e, y2e, n).round().astype(int)
    ok = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
    m[ys[ok], xs[ok]] = True
    return dilate(m, thick)


def disc(shape, c, r):
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w]
    return (xx - c[0]) ** 2 + (yy - c[1]) ** 2 <= r * r


def grid(name):
    img = read_png(SRC / f"rig_{name}.png")
    out = PROJ / "anim" / "grids"; out.mkdir(parents=True, exist_ok=True)
    vf = ("drawgrid=w=50:h=50:t=1:c=red@0.35,"
          + ",".join(f"drawtext=text={x}:x={x}+2:y=2:fontsize=16:fontcolor=red:fontfile='C\\:/Windows/Fonts/arial.ttf'"
                     for x in range(0, 1024, 100))
          + "," + ",".join(f"drawtext=text={y}:x=2:y={y}+2:fontsize=16:fontcolor=blue:fontfile='C\\:/Windows/Fonts/arial.ttf'"
                           for y in range(0, 1536, 100)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(SRC / f"rig_{name}.png"), "-vf", vf,
                    str(out / f"{name}_grid.png")], check=True)
    print(out / f"{name}_grid.png")


def cut(name, spec):
    img = remove_bg(read_png(SRC / f"rig_{name}.png"))
    H, W = img.shape[:2]
    fg = img[..., 3] > 8
    remaining = fg.copy()
    parts = {}
    # cut children before parents: order in spec is parent-first, so reverse for cutting
    order = spec["parts"]
    for pname in reversed(list(order.keys())):
        p = order[pname]
        if pname == "torso":
            continue
        cuts = p["cuts"] if "cuts" in p else [p["cut"]]
        cutl = np.zeros((H, W), bool); side = np.ones((H, W), bool)
        for c in cuts:
            cutl |= line_mask((H, W), c[0], c[1], ext=c[2] if len(c) > 2 else 0.5)
            side &= side_mask((H, W), c[0], c[1], p["seed"])
        region = remaining & ~cutl
        seed = disc((H, W), p["seed"], 4)
        piece = flood(region, seed) & side
        piece = piece | (dilate(piece, 3) & cutl & remaining & side)
        overlap = disc((H, W), p["pivot"], p.get("cap", 14)) & fg
        parts[pname] = piece | overlap
        frac = piece.sum() / fg.sum()
        limit = {"head": 0.35, "legL": 0.2, "legR": 0.2}.get(pname, 0.09)
        if frac > limit or piece.sum() < 500:
            print(f"WARNING {name}.{pname}: {frac:.1%} of figure ({piece.sum()} px)")
        remaining &= ~piece
    parts["torso"] = remaining
    face = dict(spec.get("face", {}))
    if "skin" in face:
        sx, sy = face["skin"]
        face["skinColor"] = "#%02x%02x%02x" % tuple(int(v) for v in img[sy - 2:sy + 3, sx - 2:sx + 3, :3].reshape(-1, 3).mean(0))
    top = int(np.nonzero(fg.any(1))[0].min())
    rig = {"name": name, "w": W, "h": H, "top": top, "parts": [], "face": face,
           "foot": spec.get("foot"), "walk": spec.get("walk", "bob")}
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for pname, p in order.items():
        # overlap neighbours by a few pixels so no seam shows when a part rotates
        m = parts[pname] | (dilate(parts[pname], 3) & fg)
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crop = img[y0:y1, x0:x1].copy()
        # soft 1px edge on the cut so pieces blend
        mm = m[y0:y1, x0:x1]
        crop[..., 3] = np.where(mm, crop[..., 3], 0)
        write_png(d / f"{pname}.png", crop)
        rig["parts"].append({"name": pname, "x": int(x0), "y": int(y0), "w": int(x1 - x0), "h": int(y1 - y0),
                             "pivot": p.get("pivot", [W / 2, H]), "parent": p.get("parent"), "z": p["z"]})
    (d / "rig.json").write_text(json.dumps(rig, indent=1), encoding="utf-8")
    # preview: parts tinted and exploded
    prev = np.zeros((H, W, 4), np.uint8); prev[..., :3] = 255; prev[..., 3] = 255
    colors = [(255, 80, 80), (80, 200, 80), (80, 120, 255), (230, 180, 0), (200, 0, 200), (0, 200, 200), (120, 80, 40), (255, 140, 0)]
    for k, (pname, m) in enumerate(parts.items()):
        c = np.array(colors[k % len(colors)])
        prev[m, :3] = (img[m, :3] * 0.55 + c * 0.45).astype(np.uint8)
    write_png(PROJ / "anim" / "grids" / f"{name}_parts.png", prev)
    print("cut", name, list(parts.keys()))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "grid":
        for n in sys.argv[2:]:
            grid(n)
    elif cmd == "cut":
        specs = json.loads((PROJ / "script" / "rigs.json").read_text(encoding="utf-8"))
        names = sys.argv[2:] or list(specs.keys())
        for n in names:
            cut(n, specs[n])
