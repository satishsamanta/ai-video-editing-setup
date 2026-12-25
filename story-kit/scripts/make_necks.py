"""Neck stubs, collar patches and a soft neck cut for every rig's head (and every expression head).

The head is cut from the body along a straight line, so a tilted head opens a wedge between the head's
cut and the body's cut, and whatever the line caught of the shoulders (towel, shirt collar, chain) swings
with the head. Three fixes, per head image (head.png and head_<expr>.png):
1. collar.png / collar_<expr>.png: small non-skin patches of the head image that touch the cut and stay
   low (COLLAR_H, COLLAR_A, SKIN_HUE), with their outline. Puppet.tsx draws them on the TORSO (z 51), so
   they stay put; they are removed from the head image.
2. neck.png / neck_<expr>.png + rig.json "neck" (heads -> per expression, collar flag): a stub under the
   real neck cut only (material running on through the cut: skin, cloth, or an outline crossing it
   beside the skin; not an ear/jaw/hair edge that merely rests on the shoulder, where air is right).
   Colour goes from the head's bottom colour into the body's colour under the cut over BLEND px, length
   covers MAX_TILT. It is clipped to where the torso AND every headless pose sprite are opaque, so it
   never sticks out of the figure or shows as a ghost when a sprite is up. Puppet.tsx draws it on the HEAD
   transform but behind the body (z 45 < torso 50): it turns with the head and only shows in the wedge.
3. The head image: alpha fades over FEATHER px towards the cut on those stub columns, so where the head
   dips into the collar the straight edge melts into the body instead of drawing a hard line.
Tested clean up to +-12 deg (layout tilt 10 + talk wobble).

Originals are kept in rigs/<name>/_orig/ and used as the source, so this can be re-run any time.
_orig/necks.json stores a hash of every head file this script wrote: if a head file no longer matches
(rig_cut2.py `cut` or `sprites` wrote a fresh one), the fresh file becomes the new original.

RE-RUN AFTER CUTTING: `rig_cut2.py cut <rig>` deletes neck*.png / collar*.png and rewrites head.png and
rig.json (no "neck" field -> no neck), and `rig_cut2.py sprites <rig>` rewrites head_<expr>.png and the
pose sprites the stub is clipped to. Run this script again after either (it reads the fresh files), then
scripts/anim_data.py. Note `sprites` builds its head mask from the live head.png (collar removed, cut
feathered); that only lets a sprite keep a little more of the shoulders, which the collar patch covers.

python make_necks.py [<rig> ...]
"""
import hashlib, json, math, shutil, sys
from collections import deque
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from rig_cut import dilate, read_png, write_png  # noqa: E402

RIGS = Path(__file__).resolve().parents[1] / "anim" / "public" / "rigs"
MAX_TILT = 15   # deg the stub must cover (layout tilt + talk wobble)
STUB_MIN = 18   # px below the cut, at least
OVER = 6        # px of the head's own pixels repeated above the cut (hidden by the head; covers its soft edge)
FEATHER = 7     # px of soft edge on the cut
BLEND = 10      # px over which the stub turns from the head's bottom colour into the body's colour
DARK = 80       # mean RGB below this = outline / hair
COLLAR_H = 0.20  # a light patch touching the cut and lower than this (x head height) is collar, not face
COLLAR_A = 0.06  # ... and smaller than this (x head area)
SKIN_HUE = 9    # ... and not skin (hue within this many degrees of the rig's skin colour): shaded neck stays


def sha(p):
    return hashlib.sha1(p.read_bytes()).hexdigest()


def source(d, name, stamps):
    """Original image: the backup, unless the live file was replaced since we last wrote it."""
    o, p = d / "_orig" / name, d / name
    if not o.exists() or stamps.get(name) != sha(p):
        o.parent.mkdir(exist_ok=True)
        shutil.copy2(p, o)
    return read_png(o)


def label(m):
    """4-connected components (no scipy here)."""
    h, w = m.shape
    lab = np.zeros((h, w), np.int32)
    n = 0
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        n += 1
        q = deque([(y0, x0)])
        lab[y0, x0] = n
        while q:
            y, x = q.popleft()
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    q.append((yy, xx))
    return lab, n


def torso_below(box, torso, tbox, shape):
    """Torso opacity in the head image's frame (padded with STUB rows is not needed: same size as head)."""
    h, w = shape
    out = np.zeros((h + 8, w), bool)
    th, tw = torso.shape[:2]
    oy, ox = box[1] - tbox[1], box[0] - tbox[0]
    for y in range(h + 8):
        ty = oy + y
        if not 0 <= ty < th:
            continue
        xs = np.arange(w) + ox
        ok = (xs >= 0) & (xs < tw)
        out[y, ok] = torso[ty, xs[ok], 3] > 128
    return out


def hue(c):
    r, g, b = (float(v) for v in c)
    mx, mn = max(r, g, b), min(r, g, b)
    if mx == mn:
        return -999.0
    if mx == r:
        return (60 * (g - b) / (mx - mn)) % 360
    if mx == g:
        return 60 * (b - r) / (mx - mn) + 120
    return 60 * (r - g) / (mx - mn) + 240


def sat(c):
    return (max(c) - min(c)) / max(1.0, float(max(c)))


def collar_mask(img, under, skin):
    """Head pixels that belong to the shoulders (towel, shirt collar, chain): small light patches that touch
    the cut and stay low. They are drawn on the torso, so they do not swing with the head."""
    h, w = img.shape[:2]
    a = img[..., 3]
    solid = a > 128
    lum = img[..., :3].astype(np.float32).mean(axis=2)
    light = solid & (lum >= DARK)
    lab, _ = label(light)
    # pixels at the bottom of the head with torso right under them
    edge = solid & ~np.vstack([solid[1:], np.zeros((1, w), bool)])
    near = np.zeros((h, w), bool)
    for dy in range(1, 5):
        near[:h] |= under[dy:h + dy]
    touch = edge & near
    touch = dilate(touch, 2) & light
    stat = np.zeros((h, w), bool)
    tot = solid.sum()
    for k in np.unique(lab[touch]):
        if not k:
            continue
        ys, xs = np.nonzero(lab == k)
        if ys.max() - ys.min() + 1 < COLLAR_H * h and len(ys) < COLLAR_A * tot:
            mean = img[ys, xs, :3].astype(np.float32).mean(axis=0)
            if abs(hue(mean) - hue(skin)) < SKIN_HUE and sat(mean) > 0.3:
                continue   # neck skin under a beard / chin: part of the head, not the shoulders
            stat |= lab == k
    if not stat.any():
        return stat
    # small light slivers (edge fringe) lying wholly next to a collar patch go with it
    zone = dilate(stat, 8)
    for k in np.unique(lab[zone & light & ~stat]):
        if k and not (lab == k)[~zone].any():
            stat |= lab == k
    moving_light = light & ~stat
    # outline pixels that only border collar patches, and the soft edge around them, go with the collar
    dark_or_soft = (a > 0) & ~light
    stat |= dark_or_soft & dilate(stat, 7) & ~dilate(moving_light, 2)
    return stat


def body_frame(box, torso, tbox, collar, h, w, rows):
    """Torso (with the collar patch on top) in the head image's frame, `rows` tall."""
    out = np.zeros((rows, w, 4), np.uint8)
    th, tw = torso.shape[:2]
    oy, ox = box[1] - tbox[1], box[0] - tbox[0]
    xs = np.arange(w) + ox
    ok = (xs >= 0) & (xs < tw)
    for y in range(rows):
        if 0 <= oy + y < th:
            out[y, ok] = torso[oy + y, xs[ok]]
    if collar is not None:
        ca = collar[..., 3:4].astype(np.float32) / 255
        top = out[:h].astype(np.float32)
        top[..., :3] = top[..., :3] * (1 - ca) + collar[..., :3] * ca
        top[..., 3] = np.maximum(top[..., 3], collar[..., 3])
        out[:h] = top.astype(np.uint8)
    return out


def frame_alpha(im, at, box, w, rows):
    """Opacity (>128) of image `im` placed at `at` (rig coords), in the frame of a head image at `box`."""
    out = np.zeros((rows, w), bool)
    ih, iw = im.shape[:2]
    oy, ox = box[1] - at[1], box[0] - at[0]
    xs = np.arange(w) + ox
    ok = (xs >= 0) & (xs < iw)
    for y in range(rows):
        if 0 <= oy + y < ih:
            out[y, ok] = im[oy + y, xs[ok], 3] > 128
    return out


def cut_columns(img, body, under, collar):
    """Per column: lowest solid head row, and whether body (torso or collar) starts right under it."""
    h, w = img.shape[:2]
    a = img[..., 3]
    yb = np.full(w, -1)
    cut = np.zeros(w, bool)
    dd = np.zeros(w, bool)
    for x in range(w):
        ys = np.nonzero(a[:, x] > 128)[0]
        if not len(ys):
            continue
        yb[x] = ys.max()
        bs = np.nonzero(body[yb[x] + 1:yb[x] + 4, x, 3] > 128)[0]
        # only torso right under it: what rests on a collar patch (towel, chain) is a drawn edge
        if not len(bs) or not under[yb[x] + 1:yb[x] + 4, x].any() or collar[min(h - 1, yb[x] + 1):yb[x] + 4, x].any():
            continue
        # material that runs on through the cut (neck skin, cloth, or an outline that crosses it) = the cut.
        # A drawn edge (ear, jaw, hair: dark) that only rests on the shoulder / chain / towel is not: when
        # the head lifts there, air between them is right, a filled block is not.
        solid = np.nonzero(a[:yb[x] + 1, x] >= 250)[0]
        hl = img[solid.max(), x, :3].astype(np.float32).mean() if len(solid) else 0
        bl = body[yb[x] + 1 + bs[0]:yb[x] + 3 + bs[0], x, :3].astype(np.float32).mean()
        cut[x] = hl >= DARK
        dd[x] = hl < DARK and bl < DARK
    # dark on dark only counts as an outline crossing the cut right beside the neck skin
    lc = np.nonzero(cut)[0]
    for x in np.nonzero(dd)[0]:
        if len(lc) and np.abs(lc - x).min() <= 6:
            cut[x] = True
    # ignore stray single columns (an ear tip touching the shoulder)
    for x in range(w):
        if cut[x] and not (cut[max(0, x - 2):x].any() or cut[x + 1:x + 3].any()):
            cut[x] = False
    return yb, cut


def make_stub(img, body, keep, yb, cut, stub):
    """Per cut column: the head's own lowest pixels (hidden under the head), then the colour of the body right
    under the cut, continued down but only where the body itself is (so it never sticks out of the figure).
    `keep`: where the torso AND every headless pose sprite are opaque, so no sprite shows a ghost of it."""
    h, w = img.shape[:2]
    out = np.zeros((h + stub, w, 4), np.uint8)
    a = img[..., 3]
    ext = np.zeros((h + stub, w), bool)
    for x in np.nonzero(cut)[0]:
        solid = np.nonzero(a[:yb[x] + 1, x] >= 250)[0]
        if not len(solid):
            continue
        yf = solid.max()
        for y in range(max(0, yb[x] - OVER), yf + 1):
            if a[y, x] >= 250:
                out[y, x, :3] = img[y, x, :3]
                out[y, x, 3] = 255
        bs = [y for y in range(yb[x] + 1, min(h + stub, yb[x] + 8)) if body[y, x, 3] >= 250]
        if not bs:
            continue
        c = body[bs[0]:bs[0] + 2, x, :3].astype(np.float32).mean(axis=0).astype(np.uint8)
        ys = np.arange(yf + 1, yb[x] + stub)
        ys = ys[(ys <= yb[x]) | keep[ys, x]]
        # from the head's own bottom colour into the body's colour, so neither edge shows a step
        top = img[max(0, yf - 1):yf + 1, x, :3].astype(np.float32).mean(axis=0)
        t = np.clip((ys - yf) / float(BLEND), 0, 1)[:, None]
        out[ys, x, :3] = (top * (1 - t) + c.astype(np.float32) * t).astype(np.uint8)
        out[ys, x, 3] = 255
        ext[ys, x] = True
    # soften the vertical streaks a little (3-column mean over the extension only)
    rgb = out[..., :3].astype(np.float32)
    al = ext.astype(np.float32)
    sm = rgb * al[..., None]
    cnt = al.copy()
    for dx in (-1, 1):
        sm += np.roll(rgb * al[..., None], dx, 1)
        cnt += np.roll(al, dx, 1)
    sm = sm / np.maximum(cnt, 1)[..., None]
    out[..., :3] = np.where(ext[..., None], sm, rgb).astype(np.uint8)
    return out


def feather(img, yb, cut):
    out = img.copy()
    a = img[..., 3].astype(np.float32)
    h = img.shape[0]
    for x in np.nonzero(cut)[0]:
        y = np.arange(h)
        f = np.clip((yb[x] - y + 0.5) / FEATHER, 0, 1)
        a[:, x] *= f
    out[..., 3] = np.clip(a, 0, 255).astype(np.uint8)
    return out


def run(d):
    rj = d / "rig.json"
    rig = json.loads(rj.read_text(encoding="utf-8"))
    parts = {p["name"]: p for p in rig["parts"]}
    head, torso = parts.get("head"), parts.get("torso")
    if not head or not torso or head.get("parent") != "torso":
        return
    st_file = d / "_orig" / "necks.json"
    stamps = json.loads(st_file.read_text(encoding="utf-8")) if st_file.exists() else {}
    timg = read_png(d / f"{torso['img']}.png")
    sprites = [(read_png(d / f"pose_{k}.png"), v["x"], v["y"]) for k, v in (rig.get("poses") or {}).items()
               if not v.get("keepHead") and (d / f"pose_{k}.png").exists()]
    sc = rig["face"].get("skinColor", "#e8a878").lstrip("#")
    skin = np.array([int(sc[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
    tbox = (torso["x"], torso["y"])
    variants = [(None, f"{head['img']}.png", head)] + [
        (k, f"head_{k}.png", v) for k, v in (rig.get("heads") or {}).items()]
    neck = None
    new_stamps = {}
    for key, fname, box in variants:
        if not (d / fname).exists():
            continue
        src = source(d, fname, stamps)
        h = src.shape[0]
        under = torso_below((box["x"], box["y"]), timg, tbox, src.shape[:2])
        cm = collar_mask(src, under, skin)
        img = src.copy()
        img[cm, 3] = 0
        col = None
        cname = "collar.png" if key is None else f"collar_{key}.png"
        if cm.any():
            col = src.copy()
            col[~cm, 3] = 0
            write_png(d / cname, col)
        elif (d / cname).exists():
            (d / cname).unlink()   # our own output from an earlier run
        rows = h + 8 + int(math.ceil(max(src.shape[1], 1) * math.sin(math.radians(MAX_TILT)))) + 8
        body = body_frame((box["x"], box["y"]), timg, tbox, col if cm.any() else None, h, src.shape[1], rows)
        yb, cut = cut_columns(img, body, under, cm)
        cols = np.nonzero(cut)[0]
        if len(cols) < 4:
            print(f"  {d.name}/{fname}: no neck cut found, skipped")
            continue
        piv = head["pivot"]
        reach = max(abs(box["x"] + cols[0] - piv[0]), abs(box["x"] + cols[-1] - piv[0]))
        stub = max(STUB_MIN, int(math.ceil(reach * math.sin(math.radians(MAX_TILT)))) + 8)
        keep = body[..., 3] > 128
        for sp in sprites:
            keep &= frame_alpha(sp[0], (sp[1], sp[2]), (box["x"], box["y"]), src.shape[1], rows)
        nimg = make_stub(img, body, keep, yb, cut, stub)
        nname = "neck.png" if key is None else f"neck_{key}.png"
        write_png(d / nname, nimg)
        ent = {"x": box["x"], "y": box["y"], "w": int(nimg.shape[1]), "h": int(nimg.shape[0])}
        if cm.any():
            ent["collar"] = True
        if key is None:
            neck = dict(ent)
        else:
            neck = neck or {}
            neck.setdefault("heads", {})[key] = ent
        write_png(d / fname, feather(img, yb, cut))
        new_stamps[fname] = sha(d / fname)
        print(f"  {d.name}/{fname}: cut x {cols[0]}-{cols[-1]} ({len(cols)} cols), stub {stub}px, collar {int(cm.sum())}px")
    if neck and "x" in neck:
        rig["neck"] = neck
    else:
        rig.pop("neck", None)
    rj.write_text(json.dumps(rig, indent=1), encoding="utf-8")
    stamps.update(new_stamps)
    st_file.write_text(json.dumps(stamps, indent=1), encoding="utf-8")


if __name__ == "__main__":
    only = set(sys.argv[1:])
    for d in sorted(p for p in RIGS.iterdir() if p.is_dir() and (p / "rig.json").exists()):
        if not only or d.name in only:
            print(d.name)
            run(d)
