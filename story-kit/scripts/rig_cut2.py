"""Rig cutter: seamless ball joints, hands, side-view walk rigs, pose sprites and expression heads.

python rig_cut2.py cut [<rig> ...]          rigs from script/rigs2.json -> anim/public/rigs/<rig>/
python rig_cut2.py check <rig>              overlay of joints/cuts -> anim/grids/<rig>_check.png
python rig_cut2.py sprites [<rig> ...]      align pose_*/head_* images to the rig and cut them
python rig_cut2.py fine <image> <out>       labelled 20px grid of any source image

Joint recipe (no seams at any angle): every joint is a chord straight across the limb.
pivot = chord centre, r = half the chord. The piece that is drawn in FRONT gets a disc of radius r-t
with the rest-pose pixels around the pivot, and the renderer puts an outline ring (radius r, width t)
BELOW both pieces. So the joint always reads as one rounded limb with an unbroken outline.

Side-view hips are the exception (no joint, no ring): thighN has `pivot` + `cuts` (diagonal from the crease under the
seat to the front of the hip) + `hip: {rf, rb, back}` (hidden extension under the torso), and the rig may have
`seat: {box, edge, erase}` (drawn seat bottom on the torso). See the hip rule in the style-hindi-kahani skill.
"""
import json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from rig_cut import read_png, write_png, remove_bg, dilate, flood, side_mask, line_mask, disc  # noqa: E402
from clean_sprite_white import clean_image, EXCLUDE as CLEAN_EXCLUDE  # noqa: E402

PROJ = Path(__file__).resolve().parents[1]
SRC = PROJ / "anim" / "src_images"
OUT = PROJ / "anim" / "public" / "rigs"
GRIDS = PROJ / "anim" / "grids"
SPEC = PROJ / "script" / "rigs2.json"
T = 6  # outline thickness in source pixels


def erode(m, n=1):
    return ~dilate(~m, n)


def chord(fg, p1, p2):
    """Snap a rough cut line to the limb: the fg run along the line around the segment middle."""
    p1, p2 = np.array(p1, float), np.array(p2, float)
    d = p2 - p1
    L = np.linalg.norm(d)
    u = d / L
    ts = np.arange(-0.4 * L, 1.4 * L, 0.5)
    pts = p1[None] + ts[:, None] * u[None]
    H, W = fg.shape
    xi = np.clip(pts[:, 0].round().astype(int), 0, W - 1)
    yi = np.clip(pts[:, 1].round().astype(int), 0, H - 1)
    on = fg[yi, xi]
    mid = np.argmin(np.abs(ts - L / 2))
    if not on[mid]:
        # nearest fg sample to the middle
        idx = np.nonzero(on)[0]
        mid = idx[np.argmin(np.abs(idx - mid))]
    a = mid
    while a > 0 and on[a - 1]:
        a -= 1
    b = mid
    while b < len(on) - 1 and on[b + 1]:
        b += 1
    # never run past the given endpoints by much (limb touching the body)
    a = max(a, np.argmin(np.abs(ts - 0)) - 8)
    b = min(b, np.argmin(np.abs(ts - L)) + 8)
    c1, c2 = pts[a], pts[b]
    return c1, c2


def polygon(shape, pts):
    """Filled polygon mask (even-odd rule)."""
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W]
    m = np.zeros(shape, bool)
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        if y1 == y2:
            continue
        cond = ((yy >= min(y1, y2)) & (yy < max(y1, y2)))
        xint = x1 + (yy - y1) * (x2 - x1) / (y2 - y1)
        m ^= cond & (xx < xint)
    return m


def close(m, n):
    """Morphological closing with an octagon (alternating 4- and 8-neighbour steps)."""
    def d8(x):
        x = dilate(x, 1)
        from rig_cut import shift
        return x | shift(x, 1, 1) | shift(x, -1, -1) | shift(x, 1, -1) | shift(x, -1, 1)
    o = m
    for i in range(n):
        o = d8(o) if i % 2 else dilate(o, 1)
    o = ~o
    for i in range(n):
        o = d8(o) if i % 2 else dilate(o, 1)
    return ~o


def nearest_fill(img, known, hole, iters=400):
    """Fill `hole` pixels with the colour of the nearest `known` pixel (grow outward ring by ring)."""
    out = img.copy()
    have = known.copy()
    todo = hole & ~known
    for _ in range(iters):
        if not todo.any():
            break
        grown = dilate(have, 1) & todo
        if not grown.any():
            break
        ys, xs = np.nonzero(grown)
        acc = np.zeros((len(ys), 4), np.float32)
        cnt = np.zeros(len(ys), np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            yy, xx = np.clip(ys + dy, 0, img.shape[0] - 1), np.clip(xs + dx, 0, img.shape[1] - 1)
            ok = have[yy, xx]
            acc[ok] += out[yy[ok], xx[ok]].astype(np.float32)
            cnt[ok] += 1
        out[ys, xs] = (acc / np.maximum(cnt, 1)[:, None]).astype(np.uint8)
        have |= grown
        todo &= ~grown
    return out


def dark(img, thr=70):
    rgb = img[..., :3].astype(np.int16)
    return (rgb.max(-1) < thr) & (img[..., 3] > 128)


def cut_rig(name, spec):
    src = SRC / spec.get("src", f"rig_{name}.png")
    img = remove_bg(read_png(src))
    H, W = img.shape[:2]
    fg = img[..., 3] > 8
    drk = dark(img, spec.get("dark", 70))  # lower it when clothes are nearly as dark as the outlines
    # outline pixels a limb takes along: stricter when dark cloth shading lies right beside the limb
    drk_add = dark(img, spec["dark_add"]) if "dark_add" in spec else drk
    remaining = fg.copy()
    parts, joints = {}, {}
    order = spec["parts"]
    real = [n for n in order if "dup" not in order[n]]
    for d in spec.get("discard", []):  # far limbs: removed from the torso, replaced by copies of the near limb
        cutl = np.zeros((H, W), bool); side = np.ones((H, W), bool)
        for c in d["cuts"]:
            cutl |= line_mask((H, W), c[0], c[1], thick=1, ext=c[2] if len(c) > 2 else 0.1)
            side &= side_mask((H, W), c[0], c[1], d["seed"])
        if d.get("outline"):
            reg = remaining & ~cutl & ~drk
            piece = flood(reg, disc((H, W), d["seed"], 3) & reg) & side
            free = remaining & ~drk & ~piece & ~cutl
            isl = free & ~flood(free, free & ~dilate(piece, 120)) & side & dilate(piece, 120)
            piece |= isl
            # lines touching only the far limb go with it; lines shared with the near limb stay
            other = remaining & ~drk & ~piece
            piece |= dilate(piece, T) & drk & remaining & side & ~dilate(other, 3)
        else:
            piece = flood(remaining & ~cutl, disc((H, W), d["seed"], 3)) & side
        piece |= dilate(piece, 2) & cutl & remaining & side
        print(f"  discard {name}: {piece.sum()} px")
        remaining &= ~piece
        fg &= ~piece
    for pname in reversed(real):
        p = order[pname]
        if pname == "torso":
            continue
        cutl = np.zeros((H, W), bool)
        side = np.ones((H, W), bool)
        lines_child = np.zeros((H, W), bool)
        if "joint" in p:
            c1, c2 = chord(fg, *p["joint"])
            piv = p.get("pivot") or [float((c1[0] + c2[0]) / 2), float((c1[1] + c2[1]) / 2)]
            r = float(p.get("r") or np.linalg.norm(c2 - c1) / 2)
            joints[pname] = {"c": [round(piv[0], 1), round(piv[1], 1)], "r": round(r, 1), "a": [round(v, 1) for v in c1],
                             "b": [round(v, 1) for v in c2]}
            # the cut itself: the chord line, extended a little past the limb
            lm = line_mask((H, W), c1, c2, thick=1, ext=p.get("ext", 0.6))
            cutl |= lm
            lines_child |= lm
            side &= side_mask((H, W), c1, c2, p["seed"])
        for c in p.get("cuts", []):
            lm = line_mask((H, W), c[0], c[1], thick=1, ext=c[2] if len(c) > 2 else 0.1)
            cutl |= lm
            mode = c[3] if len(c) > 3 else ""
            if mode != "free":
                side &= side_mask((H, W), c[0], c[1], p["seed"])
            if mode not in ("parent", "free"):
                lines_child |= lm
        if "color" in p:
            x0, y0, x1, y1 = p["color"]["box"]
            box = np.zeros((H, W), bool); box[y0:y1, x0:x1] = True
            rgb = img[..., :3].astype(np.int16)
            R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
            yr = ((G > 172) & (B < 150) & (R > 185)) | ((R > 165) & (G < 115) & (B < 115))
            # optional "keys": which cloth colours to take (default: the yellow/red gamcha test above)
            keys = p["color"].get("keys", ["yellowred"])
            m = np.zeros((H, W), bool)
            for ck in keys:
                if ck == "yellowred":
                    m |= yr
                elif ck == "green":  # green checks
                    m |= (G > R + 25) & (G > B)
                elif ck == "white":  # white / light grey cloth (neutral, not skin or yellow)
                    m |= (rgb.min(-1) > 150) & (rgb.max(-1) - rgb.min(-1) < 45)
            m = erode(dilate(m & box & fg, 6), 6) & box & fg
            other = fg & ~drk & ~m
            m |= dilate(m, T) & drk & box & ~dilate(other, 2)
            parts[pname] = m & remaining
            remaining &= ~m
            print(f"  colour part {name}.{pname}: {m.sum()} px")
            continue
        region = remaining & ~cutl
        roi = None
        if "box" in p:
            roi = np.zeros((H, W), bool); roi[p["box"][1]:p["box"][3], p["box"][0]:p["box"][2]] = True
        if "poly" in p:
            pm = dilate(polygon((H, W), p["poly"]), 7)
            roi = pm if roi is None else roi & pm
        if roi is not None:
            region &= roi
            side = side & roi
        th = p.get("thick", 0)  # thicken thin outlines so the flood cannot leak through anti-aliased gaps
        if p.get("outline"):
            # separate overlapping limbs along their drawn outlines
            region &= ~(dilate(drk, th) if th else drk)
        seed = np.zeros((H, W), bool)
        for sd in [p["seed"]] + p.get("seeds", []):
            seed |= disc((H, W), sd, 3)
        piece = flood(region, seed & region) & side
        if p.get("outline"):
            if th:
                piece |= dilate(piece, th) & remaining & side & ~cutl
            piece = piece | (dilate(piece, T) & drk_add & remaining & side)
            # small regions fully wrapped by this limb's lines (fingers, folds) belong to it too
            free = remaining & ~drk & ~piece & ~cutl
            box_ = roi if roi is not None else dilate(piece, 40)
            big = flood(free, free & ~box_)
            isl = free & ~big & side & box_
            piece |= isl
            piece |= dilate(piece, T) & drk_add & remaining & side
        piece = piece | (dilate(piece, 2) & lines_child & remaining & side)
        for ex in p.get("plus", []):  # explicit extra blobs (x, y, r) that belong to this part
            piece |= disc((H, W), ex[:2], ex[2]) & remaining & fg
        frac = piece.sum() / fg.sum()
        lim = p.get("max", 0.2 if pname.startswith(("leg", "thigh", "head")) else 0.09)
        if frac > lim or piece.sum() < 300:
            print(f"WARNING {name}.{pname}: {frac:.1%} of figure ({piece.sum()} px)")
        parts[pname] = piece
        if "keep" in p:  # [x0,y0,x1,y1]: inside this box the parent keeps its own copy (a saree pleat that swings out)
            kx0, ky0, kx1, ky1 = p["keep"]
            kb = np.zeros((H, W), bool); kb[ky0:ky1, kx0:kx1] = True
            remaining &= ~(piece & ~kb)
        else:
            remaining &= ~piece
    # keep only the body connected to the torso (drops loose bits such as a far shoe sole)
    tp = order["torso"].get("pivot")
    keep = (flood(fg, disc((H, W), tp, 4) & fg) & remaining) if tp is not None else remaining
    if (remaining & ~keep).sum():
        print(f"  dropped {(remaining & ~keep).sum()} loose px from {name}.torso")
        fg &= ~(remaining & ~keep)
    parts["torso"] = keep

    # holes: where a front limb covered the body (side views), fill the body from nearby body colours
    src = {}
    for ip in spec.get("inpaint", []):
        hole = np.zeros((H, W), bool)
        for pn in ip["parts"]:
            hole |= parts[pn]
        body = np.zeros((H, W), bool)
        lab = np.zeros((H, W, 4), np.uint8)
        for k, pn in enumerate(ip["into"]):
            body |= parts[pn]
            lab[parts[pn], 0] = k + 1
        n = ip.get("n", 60)
        allbody = np.zeros((H, W), bool)
        for pn, m in parts.items():
            if pn not in ip["parts"]:
                allbody |= m
        closed = close(allbody, n)
        fill = hole & closed & ~allbody
        clip = None
        if "clip" in ip:  # only fill inside these polygons (e.g. not between the legs behind a hand)
            clip = np.zeros((H, W), bool)
            for poly in ip["clip"]:
                clip |= polygon((H, W), poly)
            fill &= clip
        lum = img[..., :3].astype(np.float32) @ np.array([0.3, 0.55, 0.15], np.float32)
        known = body & ~dilate(hole, 6) & ~dilate(drk, 2)
        # outline bits the limb left on the body near the hole are repainted too (not the outer silhouette)
        band = body & dilate(hole, 6) & ~known & erode(closed, T + 3)
        if clip is not None:
            band &= erode(clip, T + 3)
        target = fill | band
        img2 = nearest_fill(img, known, target).astype(np.float32)
        # smooth the fill (harmonic relaxation) so no streaks show when the limb swings away
        ys, xs = np.nonzero(target)
        for _ in range(40):
            av = (img2[ys - 1, xs] + img2[ys + 1, xs] + img2[ys, xs - 1] + img2[ys, xs + 1]) / 4
            img2[ys, xs] = av
        img2 = np.clip(img2, 0, 255).astype(np.uint8)
        # optional: flat cloth colours instead of the smeared fill where a big limb covered the body
        # "paint": [{"poly": [[x,y],...], "color": [r,g,b]}], "ink": [[[x,y],[x,y],...], ...] (lines inside the fill)
        # "grow": n also paints body pixels within n px of the hole (the limb's drawn shadow on the cloth), interior only
        if ip.get("paint") and ip.get("grow"):
            target = target | (dilate(hole, ip["grow"]) & body & erode(closed, T + 3))
        for pt in ip.get("paint", []):
            pm = polygon((H, W), pt["poly"]) & target
            img2[pm, :3] = pt["color"]
        for ln in ip.get("ink", []):
            for a, b in zip(ln[:-1], ln[1:]):
                img2[dilate(line_mask((H, W), a, b, thick=0, ext=0), T // 2) & target, :3] = [26, 20, 18]
        lab2 = nearest_fill(lab, body, fill)
        # "assign": {"line": [p1, p2], "ref": [x, y], "part": name}: fill on ref's side of the line goes to that part,
        # the rest to the other "into" part (a straight hip cut instead of a ragged nearest-part border)
        asg = ip.get("assign")
        if asg:
            sm = side_mask((H, W), asg["line"][0], asg["line"][1], asg["ref"])
            ka = ip["into"].index(asg["part"]) + 1
            lab2[fill & sm, 0] = ka
            lab2[fill & ~sm, 0] = 1 if ka != 1 else 2
        edge = fill & ~erode(closed, T)
        if clip is not None:
            edge |= fill & ~erode(clip, T)
        img2[edge, :3] = [26, 20, 18]
        img2[target, 3] = 255
        body_img = img.copy()
        body_img[target] = img2[target]
        for k, pn in enumerate(ip["into"]):
            if pn in src:
                src[pn] = np.where(target[..., None], img2, src[pn])
            else:
                src[pn] = body_img
            parts[pn] = parts[pn] | (fill & (lab2[..., 0] == k + 1))
        print(f"  inpaint {name} under {ip['parts']}: {fill.sum()} px")
    # after the inpaint, so the hidden leg never counts as body that a hole fill must avoid
    for pname, p in order.items():
        if "extend" not in p or "dup" in p:
            continue
        # continue the limb's top rows straight up to the hip, hidden under the clothes
        m = parts[pname]
        ys_, xs_ = np.nonzero(m)
        yr = ys_.min() + p.get("extend_row", 3)
        row = np.nonzero(m[yr])[0]
        x0r, x1r = row.min(), row.max()
        cr = (x0r + x1r) / 2
        hx, hy = p["extend"]
        syn = src.get(pname, img).copy()
        em = np.zeros((H, W), bool)
        for y in range(int(hy), yr):
            dx = int(round((hx - cr) * (yr - y) / (yr - hy)))
            xa, xb = x0r + dx, x1r + dx + 1
            syn[y, xa:xb] = img[yr, x0r:x1r + 1]
            m[y, xa:xb] = img[yr, x0r:x1r + 1, 3] > 8
            em[y, xa:xb] = True
        parts[pname] = m
        src[pname] = syn
        # a child in front (knee) draws its joint disc over these rows: give it the extended pixels too
        for c, cp in order.items():
            if cp.get("parent") == pname and "dup" not in cp:
                src[c] = np.where(em[..., None], syn, src.get(c, img))
        print(f"  extended {name}.{pname} up to {p['extend']}")

    # side views: the seat stays on the torso and gets a drawn bottom edge (the far leg below it is a moving copy)
    yy, xx = np.mgrid[0:H, 0:W]
    INK = np.array([26, 20, 18, 255], np.uint8)
    seat = spec.get("seat")
    if seat:
        e = np.array(seat["edge"], float)  # polyline from the back outline to the crotch, x increasing
        bx0, by0, bx1, by1 = seat["box"]
        inbox = (xx >= max(bx0, e[0, 0])) & (xx <= min(bx1, e[-1, 0])) & (yy >= by0) & (yy < by1)
        above = yy < np.interp(xx, e[:, 0], e[:, 1])
        others = np.zeros((H, W), bool)
        for pn, m in parts.items():
            if pn != "torso":
                others |= m
        add = inbox & above & (img[..., 3] > 8) & ~others
        parts["torso"] = (parts["torso"] & ~(inbox & ~above)) | add
        tp = order["torso"]["pivot"]  # outline crumbs cut off below the seat edge
        parts["torso"] = flood(parts["torso"], disc((H, W), tp, 4) & parts["torso"])
        line = np.zeros((H, W), bool)
        for a, b in zip(e[:-1], e[1:]):
            line |= line_mask((H, W), a, b, thick=0, ext=0)
        ts = src.get("torso", img).copy()
        # drawn lines that belonged to the leg (its back edge above the crease) would hang still on the seat: paint over
        er = np.zeros((H, W), bool)
        for a, b in seat.get("erase", []):
            er |= line_mask((H, W), a, b, thick=0, ext=0)
        er = dilate(er, 5) & parts["torso"]
        if er.any():
            ts = nearest_fill(ts, parts["torso"] & ~er & ~dilate(drk, 1), er)
        ts[add & dilate(line, T)] = INK
        src["torso"] = ts
        fg |= add
        print(f"  seat {name}: {add.sum()} px on the torso")

    # side-view hip: the thigh piece is only the leg below the diagonal hip cut. Above the cut it gets a hidden
    # extension (under the torso, which is drawn in front) so no gap opens when the leg swings:
    # front half = disc rf around the pivot (tangent to the thigh's front edge, so it never bulges past the belly),
    # back half = disc rb in front of the thigh's back edge line (drawn as outline: a clean crease under the seat).
    for pname, p in order.items():
        hp = p.get("hip")
        if not hp or "dup" in p:
            continue
        P = np.array(p["pivot"], float)
        th = parts[pname]
        cols = th.any(0)
        ytop = np.where(cols, th.argmax(0), H)
        b0, b1 = hp["back"]
        front = (xx >= P[0]) & disc((H, W), P, hp["rf"])
        back = (xx < P[0]) & disc((H, W), P, hp["rb"]) & side_mask((H, W), b0, b1, P)
        E = (front | back) & (yy < ytop[None, :]) & parts["torso"] & ~th
        si = src.get(pname, img)
        known = th & ~dilate(drk, 1) & (yy < ytop[None, :] + 30)
        # "bridge": the thigh's top rows are dark in the drawing (a hem line): grow through them too, else the
        # extension keeps the drawing's colours (kurta, hand) where the growth cannot reach
        todo = (E | (th & ~known & (yy < ytop[None, :] + 30))) if hp.get("bridge") else E
        fill = nearest_fill(si, known, todo, iters=600)
        bl = line_mask((H, W), b0, b1, thick=0, ext=4.0)
        ink = (E & front & ~disc((H, W), P, hp["rf"] - T)) | (E & back & dilate(bl, T))
        fill[ink] = INK
        fill[E, 3] = 255
        src[pname] = np.where(E[..., None], fill, si)
        parts[pname] = th | E
        print(f"  hip {name}.{pname}: {E.sum()} px hidden above the cut")

    rig = {"name": name, "w": W, "h": H, "top": int(np.nonzero(fg.any(1))[0].min()), "parts": [],
           "face": dict(spec.get("face", {})), "foot": spec.get("foot"), "kind": spec.get("kind", "front"),
           "outline": "#1a1412"}
    face = rig["face"]
    if "skin" in face and "skinColor" not in face:  # a spec may give the colour when the point is unreliable
        sx, sy = face["skin"]
        face["skinColor"] = "#%02x%02x%02x" % tuple(int(v) for v in img[sy - 2:sy + 3, sx - 2:sx + 3, :3].reshape(-1, 3).mean(0))
    zs = {n: order[n]["z"] for n in order}
    images = {}
    for pname in real:
        m = parts[pname].copy()
        # joint discs on whichever piece is in front
        for child, j in joints.items():
            par = order[child]["parent"]
            if pname not in (child, par):
                continue
            front = child if zs[child] > zs[par] else par
            if pname == front:
                dm = disc((H, W), j["c"], max(2, j["r"] - T)) & (parts[child] | parts[par])
                if order[child].get("clean"):
                    inner = dm & disc((H, W), j["c"], max(2, j["r"] - T - 3)) & drk
                    si = src.get(pname, img)
                    src[pname] = np.where(inner[..., None], nearest_fill(si, dm & ~drk, inner), si)
                m |= dm
        m = m | (dilate(m, 1) & fg & ~m & dilate(parts[pname], 1))
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crop = src.get(pname, img)[y0:y1, x0:x1].copy()
        crop[..., 3] = np.where(m[y0:y1, x0:x1], crop[..., 3], 0)
        images[pname] = (crop, [int(x0), int(y0), int(x1 - x0), int(y1 - y0)])
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.png"):
        if not f.name.startswith(("pose_", "head_")):
            f.unlink()
    for pname, p in order.items():
        srcname = p.get("dup", pname)
        crop, (x0, y0, w, h) = images[srcname]
        if "dup" not in p:
            write_png(d / f"{pname}.png", crop)
        j = joints.get(srcname)
        entry = {"name": pname, "img": srcname, "x": x0, "y": y0, "w": w, "h": h, "parent": p.get("parent"), "z": p["z"],
                 "pivot": (j["c"] if j else p.get("pivot", order[srcname].get("pivot", [W / 2, H]))),
                 "filter": p.get("filter")}
        if p.get("offset"):
            entry["offset"] = p["offset"]
        if j:
            par = order[srcname]["parent"]
            mc = parts[srcname] & disc((H, W), j["c"], max(2, j["r"] - T)) & ~drk
            # fill_src: take the colour from the inpainted piece (a hand drawn over the joint must not tint it)
            cim = src.get(srcname, img) if spec.get("fill_src") else img
            col = np.median(cim[mc][:, :3], 0) if mc.any() else np.array([128, 128, 128])
            entry["joint"] = {"r": j["r"], "fill": "#%02x%02x%02x" % tuple(int(v) for v in col),
                              "z": min(p["z"], order[p.get("parent") or par]["z"]) - 1}
        rig["parts"].append(entry)
    for k in ("walk", "hand", "eye_side"):
        if k in spec:
            rig[k] = spec[k]
    (d / "rig.json").write_text(json.dumps(rig, indent=1), encoding="utf-8")
    # preview: tinted parts + joints
    prev = np.zeros((H, W, 4), np.uint8); prev[..., :3] = 255; prev[..., 3] = 255
    colors = [(255, 80, 80), (80, 200, 80), (80, 120, 255), (230, 180, 0), (200, 0, 200), (0, 200, 200), (120, 80, 40),
              (255, 140, 0), (0, 0, 0), (120, 200, 255), (255, 0, 120)]
    for k, (pname, m) in enumerate(sorted(parts.items(), key=lambda kv: kv[0] != "torso")):
        c = np.array(colors[k % len(colors)])
        prev[m, :3] = (img[m, :3] * 0.55 + c * 0.45).astype(np.uint8)
    for j in joints.values():
        ring = disc((H, W), j["c"], j["r"]) & ~disc((H, W), j["c"], j["r"] - 2)
        prev[ring, :3] = [0, 0, 0]
        prev[disc((H, W), j["c"], 4), :3] = [255, 0, 0]
    write_png(GRIDS / f"{name}_parts.png", prev)
    print("cut", name, [n for n in order])
    return rig


# ---------------------------------------------------------------- sprite alignment (pose drawings, expression heads)

def gray(img):
    a = img[..., 3:4].astype(np.float32) / 255
    rgb = img[..., :3].astype(np.float32) * a + 255 * (1 - a)
    return rgb @ np.array([0.3, 0.55, 0.15], np.float32)


def resize(g, s):
    h, w = g.shape
    nh, nw = max(2, int(round(h * s))), max(2, int(round(w * s)))
    ys = (np.arange(nh) + 0.5) / s - 0.5
    xs = (np.arange(nw) + 0.5) / s - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 2); x0 = np.clip(np.floor(xs).astype(int), 0, w - 2)
    fy = np.clip(ys - y0, 0, 1)[:, None]; fx = np.clip(xs - x0, 0, 1)[None, :]
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return a * (1 - fy) * (1 - fx) + b * (1 - fy) * fx + c * fy * (1 - fx) + d * fy * fx


def ncc(I, Tm):
    """Normalised cross-correlation of template Tm over image I (valid positions)."""
    th, tw = Tm.shape
    Tz = Tm - Tm.mean()
    tn = np.sqrt((Tz ** 2).sum()) + 1e-6
    sh = (I.shape[0] + th, I.shape[1] + tw)
    F = np.fft.rfft2(I, sh) * np.conj(np.fft.rfft2(Tz, sh))
    corr = np.fft.irfft2(F, sh)[:I.shape[0] - th + 1, :I.shape[1] - tw + 1]
    S1 = np.pad(I, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    S2 = np.pad(I * I, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    def box(S):
        return S[th:, tw:] - S[:-th, tw:] - S[th:, :-tw] + S[:-th, :-tw]
    n = th * tw
    var = box(S2) - box(S1) ** 2 / n
    return corr / (np.sqrt(np.maximum(var, 1e-3)) * tn)


def align(rig_img, spr_img, box_xywh, search=220, scales=np.arange(0.74, 1.32, 0.01)):
    """Find s, u, v so that rig point (x, y) <-> sprite point (u + s*(x-x0), v + s*(y-y0))."""
    x0, y0, w, h = box_xywh
    Tm = gray(rig_img)[y0:y0 + h, x0:x0 + w]
    G = gray(spr_img)
    best = (-2, None)
    k = 0.5  # coarse search at half resolution
    Gs = resize(G, k)
    for s in scales:
        Ts = resize(Tm, s * k)
        cx, cy = x0 * k, y0 * k
        sx0, sy0 = int(max(0, cx - search * k)), int(max(0, cy - search * k))
        win = Gs[sy0:int(cy + search * k + Ts.shape[0]), sx0:int(cx + search * k + Ts.shape[1])]
        if win.shape[0] <= Ts.shape[0] or win.shape[1] <= Ts.shape[1]:
            continue
        c = ncc(win, Ts)
        i = np.unravel_index(np.argmax(c), c.shape)
        if c[i] > best[0]:
            best = (c[i], (s, (sx0 + i[1]) / k, (sy0 + i[0]) / k))
    sc, (s, u, v) = best
    # refine at full resolution
    best2 = (-2, None)
    for s2 in np.arange(s - 0.012, s + 0.0121, 0.003):
        Ts = resize(Tm, s2)
        ux, vy = int(u - 12), int(v - 12)
        win = G[max(0, vy):vy + Ts.shape[0] + 24, max(0, ux):ux + Ts.shape[1] + 24]
        c = ncc(win, Ts)
        i = np.unravel_index(np.argmax(c), c.shape)
        if c[i] > best2[0]:
            best2 = (c[i], (s2, max(0, ux) + i[1], max(0, vy) + i[0]))
    return best2[0], best2[1]


def warp(spr, s, u, v, x0, y0, W, H):
    """Resample the sprite into rig coordinates (premultiplied bilinear)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sx = u + s * (xx - x0); sy = v + s * (yy - y0)
    h, w = spr.shape[:2]
    a = spr[..., 3:4].astype(np.float32) / 255
    pm = np.concatenate([spr[..., :3].astype(np.float32) * a, a * 255], -1)
    xi = np.floor(sx).astype(int); yi = np.floor(sy).astype(int)
    fx = (sx - xi)[..., None]; fy = (sy - yi)[..., None]
    def at(y, x):
        ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
        o = np.zeros((H, W, 4), np.float32)
        o[ok] = pm[y[ok], x[ok]]
        return o
    o = (at(yi, xi) * (1 - fx) * (1 - fy) + at(yi, xi + 1) * fx * (1 - fy) + at(yi + 1, xi) * (1 - fx) * fy
         + at(yi + 1, xi + 1) * fx * fy)
    al = o[..., 3:4] / 255
    rgb = np.where(al > 1e-3, o[..., :3] / np.maximum(al, 1e-3), 0)
    return np.concatenate([np.clip(rgb, 0, 255), o[..., 3:4]], -1).astype(np.uint8)


def head_mask(img, spec):
    """The head piece of a rig-frame image, cut with the rig's head cut lines."""
    H, W = img.shape[:2]
    fg = img[..., 3] > 8
    p = spec["parts"]["head"]
    cutl = np.zeros((H, W), bool); side = np.ones((H, W), bool)
    lines = [p["joint"]] if "joint" in p else []
    lines += p.get("cuts", [])
    for c in lines:
        cutl |= line_mask((H, W), c[0], c[1], thick=1, ext=c[2] if len(c) > 2 and not isinstance(c[2], str) else 0.1)
        if not (len(c) > 3 and c[3] == "free"):  # "free" lines only block the flood, like in cut_rig
            side &= side_mask((H, W), c[0], c[1], p["seed"])
    piece = flood(fg & ~cutl, disc((H, W), p["seed"], 3)) & side
    return piece | (dilate(piece, 2) & cutl & side & fg)


def sprites(name, spec, rig):
    d = OUT / name
    rimg = remove_bg(read_png(SRC / spec.get("src", f"rig_{name}.png")))
    H, W = rimg.shape[:2]
    head = next(p for p in rig["parts"] if p["name"] == "head")
    hb = [head["x"], head["y"], head["w"], head["h"]]
    out = {"poses": {}, "heads": {}}
    keep_head = set(spec.get("keep_head", []))
    for f in sorted(SRC.glob(f"pose_{name}_*.png")) + sorted(SRC.glob(f"head_{name}_*.png")):
        kind, _, tag = f.stem.split("_", 2)
        spr = remove_bg(read_png(f))
        if tag in spec.get("align_identity", []):
            # drawing on the rig's own canvas whose head is tilted/bent (auto-align would pick a wrong scale)
            score, (s, u, v) = 0.0, (1.0, float(hb[0]), float(hb[1]))
        else:
            score, (s, u, v) = align(rimg, spr, hb)
        wimg = warp(spr, s, u, v, hb[0], hb[1], W, H)
        print(f"  {f.stem}: match {score:.3f} scale {s:.3f}")
        # the head region = the rig's own head shape (grown a little), above the neck line
        hm = np.zeros((H, W), bool)
        ha = read_png(d / "head.png")[..., 3] > 8
        hm[hb[1]:hb[1] + hb[3], hb[0]:hb[0] + hb[2]] = ha
        nl = spec["parts"]["head"]["cuts"][0]
        hm = dilate(hm, 10) & side_mask((H, W), nl[0], nl[1], spec["parts"]["head"]["seed"]) & (wimg[..., 3] > 8)
        if kind == "pose":
            hm &= dilate(head_mask(wimg, spec), 2) | dilate(np.pad(ha, ((hb[1], H - hb[1] - hb[3]), (hb[0], W - hb[0] - hb[2]))), 3)
        if kind == "head":
            m = hm
            hf = spec.get("head_fill")
            if hf:
                # "head_fill": 0.72 -> below this fraction of the head box, rig-head pixels the expression
                # drawing leaves empty (shawl/collar beside the neck) are taken from the rig image, so the
                # expression head never opens a hole in the shoulders
                band = np.zeros((H, W), bool)
                band[int(hb[1] + hf * hb[3]):hb[1] + hb[3] + 20] = True
                # only behind the neck (faces look right): in front, a bowed chin would get the rig's chin line
                band[:, int(head["pivot"][0]):] = False
                # ~m, not ~alpha: the live head.png lost its collar patch to make_necks.py, so hm misses
                # shoulder pixels the expression drawing may well have
                fill = head_mask(rimg, spec) & band & ~m
                wimg = wimg.copy()
                wimg[fill] = rimg[fill]
                m = m | fill
                print(f"    head_fill: {int(fill.sum())} px")
        elif tag in keep_head:
            m = wimg[..., 3] > 8
        else:
            m = (wimg[..., 3] > 8) & ~hm
            mb = spec.get("min_bit")
            if mb:
                # "min_bit": 2500 -> loose bits of the drawn head (hair wisps, an ear edge) that the rig head
                # does not cover: drop pieces smaller than this near the head
                from scipy import ndimage
                lab, n = ndimage.label(m & (wimg[..., 3] > 60), np.ones((3, 3)))
                near = dilate(hm, 40)
                sizes = np.bincount(lab.ravel(), minlength=n + 1)
                small = [k for k in range(1, n + 1) if sizes[k] < mb and near[lab == k].any()]
                if small:
                    drop = dilate(np.isin(lab, small), 2) & ~dilate(np.isin(lab, [k for k in range(1, n + 1) if k not in small]), 1)
                    m &= ~drop
                    print(f"    min_bit: dropped {len(small)} bit(s), {int(drop.sum())} px")
            # keep the neck under the rig head a little longer so no gap opens when the head turns
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crop = wimg[y0:y1, x0:x1].copy()
        crop[..., 3] = np.where(m[y0:y1, x0:x1], crop[..., 3], 0)
        # white paper enclosed by the drawing (arm on the hip, between arm and body) survives remove_bg's
        # flood from the border: make those pockets transparent, keep real white cloth
        # "keep_white": {"head_sad": [[x0, y0, x1, y1]]} (crop px): real whites the pocket test would take (eye whites)
        keep = tuple(CLEAN_EXCLUDE.get(f"{name}/{kind}_{tag}.png", ())) + tuple(
            tuple(b) for b in spec.get("keep_white", {}).get(f"{kind}_{tag}", []))
        crop, gone, _ = clean_image(crop, keep)
        if gone:
            print(f"    cleared {len(gone)} white pocket(s): {[c['box'] for c in gone]}")
        # "clear_white": {"pose_itch": [[x0, y0, x1, y1]]}: paper pockets (crop px) just under the auto test's thresholds
        force = spec.get("clear_white", {}).get(f"{kind}_{tag}", [])
        if force:
            from clean_sprite_white import candidates, clear_regions
            fm = np.zeros(crop.shape[:2], bool)
            for c in candidates(crop):
                bx = c["box"]; cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
                if any(f[0] <= cx <= f[2] and f[1] <= cy <= f[3] for f in force):
                    fm |= c["mask"]
                    print(f"    cleared forced pocket {bx}")
            if fm.any():
                crop = clear_regions(crop, fm)
        write_png(d / f"{kind}_{tag}.png", crop)
        ent = {"x": int(x0), "y": int(y0), "w": int(x1 - x0), "h": int(y1 - y0), "score": round(float(score), 3)}
        if kind == "pose":
            ent["keepHead"] = tag in keep_head
            hand = spec.get("pose_hands", {}).get(tag)
            if hand:
                ent["hand"] = hand
            out["poses"][tag] = ent
        else:
            out["heads"][tag] = ent
    rig.update(out)
    (d / "rig.json").write_text(json.dumps(rig, indent=1), encoding="utf-8")
    return out


def fine(src, out):
    img = read_png(Path(src))[..., :3].copy()
    for x in range(0, img.shape[1], 20):
        img[:, x] = [255, 0, 0] if x % 100 == 0 else (img[:, x] * 0.5 + np.array([255, 150, 150]) * 0.5).astype(np.uint8)
    for y in range(0, img.shape[0], 20):
        img[y, :] = [0, 0, 255] if y % 100 == 0 else (img[y, :] * 0.5 + np.array([150, 150, 255]) * 0.5).astype(np.uint8)
    a = np.full(img.shape[:2] + (4,), 255, np.uint8); a[..., :3] = img
    write_png(Path(out), a)


if __name__ == "__main__":
    cmd = sys.argv[1]
    specs = json.loads(SPEC.read_text(encoding="utf-8")) if SPEC.exists() else {}
    names = sys.argv[2:] or list(specs.keys())
    if cmd == "cut":
        for n in names:
            cut_rig(n, specs[n])
    elif cmd == "sprites":
        for n in names:
            rig = json.loads((OUT / n / "rig.json").read_text(encoding="utf-8"))
            sprites(n, specs[n], rig)
    elif cmd == "fine":
        fine(sys.argv[2], sys.argv[3])


def check(name, spec, out):
    """Draw raw cut lines (red), snapped chords (green) and seeds (blue) over the rig image."""
    img = remove_bg(read_png(SRC / spec.get("src", f"rig_{name}.png")))
    H, W = img.shape[:2]
    fg = img[..., 3] > 8
    o = np.full((H, W, 4), 255, np.uint8)
    a = img[..., 3:4].astype(np.float32) / 255
    o[..., :3] = (img[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
    for pname, p in spec["parts"].items():
        if "dup" in p:
            continue
        for c in ([p["joint"]] if "joint" in p else []) + p.get("cuts", []):
            o[line_mask((H, W), c[0], c[1], thick=1, ext=0)] = [255, 0, 0, 255]
        if "joint" in p:
            c1, c2 = chord(fg, *p["joint"])
            o[line_mask((H, W), c1, c2, thick=1, ext=0)] = [0, 200, 0, 255]
        if "seed" in p:
            o[disc((H, W), p["seed"], 6)] = [0, 0, 255, 255]
    for d in spec.get("discard", []):
        for c in d["cuts"]:
            o[line_mask((H, W), c[0], c[1], thick=1, ext=0)] = [255, 0, 255, 255]
        o[disc((H, W), d["seed"], 6)] = [255, 0, 255, 255]
    if "seat" in spec:
        e = spec["seat"]["edge"]
        for a, b in zip(e[:-1], e[1:]):
            o[line_mask((H, W), a, b, thick=1, ext=0)] = [255, 140, 0, 255]
    for p in spec["parts"].values():
        if "hip" in p:
            hp = p["hip"]
            o[line_mask((H, W), hp["back"][0], hp["back"][1], thick=1, ext=0.6)] = [0, 160, 255, 255]
            for r in (hp["rf"], hp["rb"]):
                o[disc((H, W), p["pivot"], r) & ~disc((H, W), p["pivot"], r - 2)] = [0, 160, 255, 255]
    write_png(Path(out), o)


if __name__ == "__main__" and sys.argv[1] == "check":
    specs = json.loads(SPEC.read_text(encoding="utf-8"))
    check(sys.argv[2], specs[sys.argv[2]], sys.argv[3])
