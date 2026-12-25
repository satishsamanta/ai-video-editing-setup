"""Remove leftover white background trapped inside cut-out character sprites.

The cutters flood-fill the white paper from the image border, so paper that is enclosed by the drawing
(between an arm on the hip and the body, between the legs, inside a bent elbow) survives as opaque white.
This finds those pockets and makes them transparent, keeping real white cloth.

A pocket is an opaque near-white connected region that is
  - flat: almost no colour variation (paper is a uniform white; cloth has shading and fold lines),
  - bright: mean very close to pure white,
  - large enough not to be an eye white, tooth or highlight,
  - ringed by the drawing's dark outline (most of its border pixels sit next to dark ink).
Cloth that happens to pass these tests can be protected with exclude boxes (see EXCLUDE).

python clean_sprite_white.py scan  [<rig> ...] [--out <dir>]   list candidates, write check images, change nothing
python clean_sprite_white.py clean [<rig> ...] [--out <dir>]   clean in place, back up originals to <rig>/_orig/
python clean_sprite_white.py check <before.png> <after.png> <out.png>   side by side over magenta and dark
"""
import shutil, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_cut import read_png, write_png, dilate  # noqa: E402

PROJ = Path(__file__).resolve().parents[1]
RIGS = PROJ / "anim" / "public" / "rigs"

# per-file boxes (x0, y0, x1, y1 in the PNG's pixels) that are real white cloth and must be kept,
# e.g. "boy/pose_point.png": [(10, 20, 200, 300)]
EXCLUDE = {}

WHITE_MIN = 225      # same "white paper" test as rig_cut.remove_bg: min channel > 225 and low chroma
WHITE_CHROMA = 30
MIN_AREA = 150       # smaller pockets are teeth, highlights and specks
FLAT_STD = 4.5       # paper: std of brightness inside the pocket (cloth folds and stripes go above this)
# Measured on real rigs: paper pockets have mean 251.4-253.0 and median 253-254;
# eye whites, the white kurta/dhoti/vest/turban and shirt stripes all have median <= 251.7.
BRIGHT_MEAN = 251.0
BRIGHT_MED = 252.5
INK = 110            # a border pixel counts as outlined when dark ink (min channel < INK) is within 3 px
INK_RATIO = 0.6      # share of the pocket border that must be outlined


def label(mask):
    """4-connected components of mask: int array, 0 = background, labels are arbitrary positive ints."""
    h, w = mask.shape
    big = h * w + 1
    L = np.where(mask, np.arange(1, h * w + 1).reshape(h, w), big)
    while True:
        n = L.copy()
        np.minimum(n[1:], L[:-1], out=n[1:]); np.minimum(n[:-1], L[1:], out=n[:-1])
        np.minimum(n[:, 1:], L[:, :-1], out=n[:, 1:]); np.minimum(n[:, :-1], L[:, 1:], out=n[:, :-1])
        n = np.where(mask, n, big)
        flat = n.ravel()
        jump = np.where(mask, flat[np.clip(n - 1, 0, h * w - 1)], big)  # pointer jumping
        n = np.minimum(n, jump)
        if np.array_equal(n, L):
            break
        L = n
    return np.where(mask, L, 0)


def candidates(img):
    """All opaque near-white regions >= MIN_AREA with their stats."""
    rgb = img[..., :3].astype(np.int16)
    mn, mx = rgb.min(-1), rgb.max(-1)
    white = (img[..., 3] > 250) & (mn > WHITE_MIN) & (mx - mn < WHITE_CHROMA)
    if not white.any():
        return []
    lab = label(white)
    ids, counts = np.unique(lab[lab > 0], return_counts=True)
    ink = dilate(mn < INK, 3)
    clear = img[..., 3] < 128
    lum = rgb.mean(-1)
    out = []
    for i, c in zip(ids, counts):
        if c < MIN_AREA:
            continue
        m = lab == i
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = m[y0:y1, x0:x1]
        pad = np.pad(sub, 1)
        inner = pad[1:-1, 1:-1] & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
        border = sub & ~inner
        ring = dilate(np.pad(m[y0:y1, x0:x1], 3), 2)[3:-3, 3:-3] & ~sub  # just outside the region
        out.append({
            "mask": m, "box": (int(x0), int(y0), int(x1), int(y1)), "area": int(c),
            "mean": float(lum[m].mean()), "std": float(lum[m].std()), "med": float(np.median(lum[m])),
            "ink": float(ink[y0:y1, x0:x1][border].mean()) if border.any() else 0.0,
            "touch_clear": float(clear[y0:y1, x0:x1][ring].mean()) if ring.any() else 0.0,
            # thin lines inside the box that the region wraps around (fold lines, stripes) show up as holes
            "fill": float(c / ((y1 - y0) * (x1 - x0))),
        })
    return out


def is_gap(c, excludes=()):
    for (ex0, ey0, ex1, ey1) in excludes:
        x0, y0, x1, y1 = c["box"]
        ix = max(0, min(x1, ex1) - max(x0, ex0)); iy = max(0, min(y1, ey1) - max(y0, ey0))
        if ix * iy > 0.3 * (x1 - x0) * (y1 - y0):
            return False
    return (c["std"] < FLAT_STD and c["mean"] > BRIGHT_MEAN and c["med"] > BRIGHT_MED
            and c["ink"] > INK_RATIO and c["touch_clear"] < 0.05)


def clear_regions(img, mask):
    """Make mask transparent with a soft 2 px edge; un-mix the white from the anti-aliased outline next to it."""
    out = img.copy()
    a = out[..., 3].astype(np.float32)
    a[mask] = 0
    rgb = img[..., :3].astype(np.float32)
    lum = rgb.mean(-1)
    # the 2 px next to the pocket: grey pixels there are the black outline anti-aliased against the white paper.
    # Treat them as black ink (~10) over paper (255): coverage = how far from white they are. Coloured pixels
    # (skin, shirt) are drawing and stay as they are.
    band = dilate(mask, 2) & ~mask & (img[..., 3] > 0) & (rgb.max(-1) - rgb.min(-1) < 40)
    cov = np.clip((255 - lum) / (255 - 10.0), 0, 1)
    nb = np.minimum(a, cov * 255)
    a = np.where(band, nb, a)
    al = np.maximum(a / 255.0, 0.02)
    dec = (rgb - (1 - al[..., None]) * 255) / al[..., None]
    out[..., :3] = np.where(band[..., None], np.clip(dec, 0, 255), rgb).astype(np.uint8)
    out[..., 3] = a.astype(np.uint8)
    out[mask, :3] = 0
    return out


def clean_image(img, excludes=()):
    """Return (cleaned image, list of removed candidates, list of kept candidates)."""
    cs = candidates(img)
    for c in cs:
        c["gap"] = is_gap(c, excludes)
    gone = [c for c in cs if c["gap"]]
    kept = [c for c in cs if not c["gap"]]
    if not gone:
        return img, gone, kept
    m = np.zeros(img.shape[:2], bool)
    for c in gone:
        m |= c["mask"]
    return clear_regions(img, m), gone, kept


def over(img, col):
    a = img[..., 3:4].astype(np.float32) / 255
    return (img[..., :3] * a + np.array(col, np.float32) * (1 - a)).astype(np.uint8)


def check_image(before, after, marks=()):
    """before|after over magenta (top) and dark (bottom); removed regions outlined in green on 'before'."""
    h, w = before.shape[:2]
    rows = []
    for col in ((255, 0, 255), (30, 34, 48)):
        b = over(before, col); a = over(after, col)
        for c in marks:
            edge = dilate(c["mask"], 2) & ~c["mask"]
            b[edge] = (0, 220, 0)
        gap = np.full((h, 8, 3), 128, np.uint8)
        rows.append(np.concatenate([b, gap, a], 1))
    o = np.concatenate([rows[0], np.full((8, rows[0].shape[1], 3), 128, np.uint8), rows[1]], 0)
    full = np.full(o.shape[:2] + (4,), 255, np.uint8); full[..., :3] = o
    return full


def same_cut(orig, cur):
    """True when cur is orig with only its white pockets changed (so orig is a valid backup of this cut).
    After a re-cut the sprite differs elsewhere too, and the old backup must not be used."""
    if orig.shape != cur.shape:
        return False
    diff = np.any(orig != cur, -1)
    if not diff.any():
        return True
    m = np.zeros(diff.shape, bool)
    for c in candidates(orig):
        if c["med"] > 250:
            m |= c["mask"]
    return not (diff & ~dilate(m, 3)).any()


def files(rigs):
    for r in rigs:
        for f in sorted((RIGS / r).glob("*.png")):
            yield f


def main():
    args = sys.argv[1:]
    out = None
    if "--out" in args:
        i = args.index("--out"); out = Path(args[i + 1]); del args[i:i + 2]
    cmd, rigs = args[0], args[1:]
    if cmd == "check":
        b, a = read_png(Path(rigs[0])), read_png(Path(rigs[1]))
        write_png(Path(rigs[2]), check_image(b, a))
        return
    rigs = rigs or sorted(p.name for p in RIGS.iterdir() if p.is_dir())
    for f in files(rigs):
        key = f"{f.parent.name}/{f.name}"
        bak = f.parent / "_orig" / f.name
        img = read_png(f)
        if bak.exists() and same_cut(read_png(bak), img):
            # work from the untouched original, so re-running clean (e.g. after a tweak) never stacks edits
            img = read_png(bak)
        new, gone, kept = clean_image(img, EXCLUDE.get(key, ()))
        for c in gone + kept:
            tag = "GAP " if c["gap"] else "keep"
            print(f"{tag} {key} box={c['box']} area={c['area']} mean={c['mean']:.1f} std={c['std']:.2f} "
                  f"med={c['med']:.1f} ink={c['ink']:.2f} clear={c['touch_clear']:.2f} fill={c['fill']:.2f}")
        if not gone:
            continue
        if out:
            write_png(out / f"{f.parent.name}__{f.stem}.png", check_image(img, new, gone))
        if cmd == "clean":
            bak = f.parent / "_orig" / f.name
            if not bak.exists():
                bak.parent.mkdir(exist_ok=True)
                shutil.copy2(f, bak)
            write_png(f, new)
            print(f"  cleaned {key} (backup {bak.relative_to(RIGS)})")


if __name__ == "__main__":
    main()
