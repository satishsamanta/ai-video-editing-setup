"""Remove leftover white background from cut-out PNGs (numpy only).

Codex drawings come on white paper. After the first cut-out, flat white areas can stay
opaque: inside an open cart, between wheel spokes, inside a lantern handle. This script
finds them and makes them transparent with a soft edge.

    python clean_white.py file.png [--out out.png] [--exclude x0,y0,x1,y1 ...] [--include ...]
                          [--min-area 300] [--white 236] [--preview mask.png]
    python clean_white.py --spec scripts/clean_white_props.json [--dry]

A removed region is a 4-connected group of opaque near-white pixels
(min(R,G,B) >= --white and max-min <= --sat) that
  * is big enough (--min-area) and flat (luminance std <= --flat),
  * and either touches the transparent outside or is an enclosed gap whose rim is mostly
    outline (dark) pixels (--rim-dark fraction).
Pixels inside an --exclude box are never touched (real white: glow, salt, shine).
Near-white pixels inside an --include box are removed even if the group fails the tests.

Edge: pixels within --band px of a removed region are un-mixed from white: each is treated
as a blend of white and the strongest colour near it (F), giving alpha = |c-W|/|F-W| and the
un-mixed colour. Dark outlines stay opaque, antialiased white fringes turn transparent, so
no white halo is left.

Spec JSON: {"defaults": {...}, "files": {"path/rel/to/project.png": {"exclude": [[x0,y0,x1,y1]], ...}}}
With "backup": "dir" (relative to project) each original is copied there once before writing.
"""
import argparse, json, shutil, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_cut import read_png, write_png  # noqa: E402

PROJ = Path(__file__).resolve().parents[1]
DEFAULTS = dict(white=236, sat=22, min_area=300, flat=6.0, rim_dark=0.45, band=3,
                exclude=[], include=[])


def shift(m, dy, dx, fill=0):
    o = np.full_like(m, fill)
    h, w = m.shape[:2]
    o[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return o


def dilate(m, n=1):
    for _ in range(n):
        m = m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)
    return m


def label(mask):
    """4-connected component labels (label = smallest flat index in the group, -1 outside)."""
    h, w = mask.shape
    big = h * w
    lab = np.where(mask, np.arange(big).reshape(h, w), big)
    while True:
        m = lab
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m = np.minimum(m, np.where(mask, shift(lab, dy, dx, big), big))
        flat = np.append(m.ravel(), big)
        for _ in range(4):  # pointer jumping
            flat[:-1] = flat[flat[:-1]]
        m = flat[:-1].reshape(h, w)
        if np.array_equal(m, lab):
            break
        lab = m
    return np.where(mask, lab, -1)


def box_mask(shape, boxes):
    m = np.zeros(shape, bool)
    for x0, y0, x1, y1 in boxes:
        m[max(y0, 0):y1, max(x0, 0):x1] = True
    return m


def clean(img, cfg, log=print):
    rgb = img[..., :3].astype(np.float32)
    alpha = img[..., 3].astype(np.float32) / 255
    h, w = alpha.shape
    lum = rgb.mean(-1)
    mn, mx = rgb.min(-1), rgb.max(-1)
    excl = box_mask((h, w), cfg["exclude"])
    incl = box_mask((h, w), cfg["include"])
    white = (alpha > 0.5) & (mn >= cfg["white"]) & (mx - mn <= cfg["sat"]) & ~excl
    outside = alpha < 0.1
    dark = (lum < 110) & (alpha > 0.5)

    lab = label(white)
    ids, inv, counts = np.unique(lab.ravel(), return_inverse=True, return_counts=True)
    inv = inv.reshape(h, w)
    remove = np.zeros((h, w), bool)
    touch_out = dilate(outside, 2)
    found = []
    for k, (i, n) in enumerate(zip(ids, counts)):
        if i < 0:
            continue
        comp = inv == k
        forced = (comp & incl).any()
        if n < cfg["min_area"] and not forced:
            continue
        std = float(lum[comp].std())
        touches = bool((comp & touch_out).any())
        rim = dilate(comp, 3) & ~comp & ~white
        rim_dark = float((dark | outside)[rim].mean()) if rim.any() else 0.0
        ok = std <= cfg["flat"] and (touches or rim_dark >= cfg["rim_dark"])
        ys, xs = np.nonzero(comp)
        box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        if ok or forced:
            remove |= comp if ok else (comp & incl)
            found.append(dict(box=box, area=int(n), std=round(std, 1), touches=touches,
                              rim_dark=round(rim_dark, 2), forced=forced and not ok))
        elif n >= 2000:
            log(f"   kept white group {box} area={n} std={std:.1f} rim_dark={rim_dark:.2f}")
    for f in found:
        log(f"   removed {f}")

    # soft edge: un-mix white from the band around the removed area
    W = np.array([255, 255, 255], np.float32)
    band = dilate(remove, cfg["band"]) & ~remove & ~excl & (alpha > 0)
    dist = np.linalg.norm(rgb - W, axis=-1)
    dist_k = np.where(remove, -1, dist)
    best_d = dist_k.copy()
    best_c = rgb.copy()
    r = cfg["band"]
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dy * dy + dx * dx > r * r + 1:
                continue
            d = shift(dist_k, dy, dx, -1)
            better = d > best_d
            best_d = np.where(better, d, best_d)
            best_c = np.where(better[..., None], shift(rgb, dy, dx), best_c)
    fw = best_c - W
    a_new = np.clip(((rgb - W) * fw).sum(-1) / np.maximum((fw * fw).sum(-1), 1e-3), 0, 1)
    a_new = np.where(best_d < 25, 0.0, a_new)  # nothing coloured nearby: pure white fringe
    unmixed = np.clip(W + (rgb - W) / np.maximum(a_new, 1e-3)[..., None], 0, 255)
    use = band & (a_new < 0.999)
    out_rgb = np.where(use[..., None], unmixed, rgb)
    out_a = np.where(use, alpha * a_new, alpha)
    out_a[remove] = 0

    # give fully transparent pixels next to the drawing a nearby colour (no white bleed when scaled)
    clear = out_a <= 0.02
    have = ~clear
    col = out_rgb.copy()
    for _ in range(3):
        acc = np.zeros_like(col)
        cnt = np.zeros((h, w), np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            hv = shift(have, dy, dx)
            acc += np.where(hv[..., None], shift(col, dy, dx), 0)
            cnt += hv
        fill = clear & ~have & (cnt > 0)
        col[fill] = acc[fill] / cnt[fill][:, None]
        have = have | fill
    out_rgb = np.where((clear & remove | clear & band)[..., None], col, out_rgb)

    out = np.dstack([out_rgb, out_a * 255]).round().clip(0, 255).astype(np.uint8)
    return out, remove, band, found


def preview(img, remove, band, path):
    """Removed area in red, soft band in cyan, over the original."""
    p = img[..., :3].astype(np.float32).copy()
    p[remove] = p[remove] * 0.3 + np.array([255, 0, 0]) * 0.7
    p[band] = p[band] * 0.3 + np.array([0, 220, 255]) * 0.7
    a = img[..., 3:4].astype(np.float32) / 255
    p = p * a + np.array([255, 0, 255], np.float32) * (1 - a)
    write_png(Path(path), np.dstack([p, np.full(p.shape[:2], 255)]).astype(np.uint8))


def run(src, out, cfg, prev=None, backup=None, dry=False):
    print(f"{src.name}:")
    img = read_png(src)
    res, remove, band, found = clean(img, cfg)
    if prev:
        preview(img, remove, band, prev)
    if dry or not found:
        print("   (no change written)" if not found else "   (dry run)")
        return
    if backup:
        b = backup / src.name
        if not b.exists():
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, b)
            print(f"   backup -> {b}")
    write_png(out, res)
    print(f"   wrote {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--out")
    ap.add_argument("--spec")
    ap.add_argument("--only", nargs="*", help="with --spec: only files whose name contains one of these")
    ap.add_argument("--preview", help="mask preview image (file mode) or folder (spec mode)")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--exclude", nargs="*", default=[])
    ap.add_argument("--include", nargs="*", default=[])
    for k in ("white", "sat", "min_area", "band"):
        ap.add_argument("--" + k.replace("_", "-"), type=int)
    for k in ("flat", "rim_dark"):
        ap.add_argument("--" + k.replace("_", "-"), type=float)
    a = ap.parse_args()

    if a.spec:
        spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
        base = {**DEFAULTS, **spec.get("defaults", {})}
        backup = PROJ / spec["backup"] if spec.get("backup") else None
        for rel, fc in spec["files"].items():
            if a.only and not any(o in rel for o in a.only):
                continue
            src = PROJ / rel
            prev = Path(a.preview) / f"{src.stem}_mask.png" if a.preview else None
            run(src, src, {**base, **fc}, prev, backup, a.dry)
        return

    cfg = dict(DEFAULTS)
    for k in ("white", "sat", "min_area", "band", "flat", "rim_dark"):
        if getattr(a, k) is not None:
            cfg[k] = getattr(a, k)
    cfg["exclude"] = [list(map(int, b.split(","))) for b in a.exclude]
    cfg["include"] = [list(map(int, b.split(","))) for b in a.include]
    src = Path(a.file)
    run(src, Path(a.out) if a.out else src, cfg, a.preview, None, a.dry)


if __name__ == "__main__":
    main()
