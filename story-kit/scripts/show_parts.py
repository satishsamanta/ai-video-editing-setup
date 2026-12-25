"""Sheet of every part PNG of a rig on a green background, each in its own tile, plus the assembled rest pose."""
import json, sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from rig_cut import read_png, write_png
rig = sys.argv[1]; out = Path(sys.argv[2])
d = Path(__file__).resolve().parents[1] / "anim" / "public" / "rigs" / rig
r = json.loads((d / "rig.json").read_text())
def over(c, im, x, y):
    h, w = im.shape[:2]; a = im[..., 3:4] / 255.0
    c[y:y+h, x:x+w, :3] = (im[..., :3] * a + c[y:y+h, x:x+w, :3] * (1 - a)).astype(np.uint8)
tiles = []
full = np.zeros((1536, 1024, 4), np.uint8); full[..., :3] = [140, 200, 140]; _ = None
for p in sorted([p for p in r["parts"] if p["img"] == p["name"]], key=lambda p: p["z"]):
    im = read_png(d / f"{p['name']}.png")
    over(full, im, p["x"], p["y"])
    t = np.zeros((420, 300, 4), np.uint8); t[..., :3] = [140, 200, 140]; _ = None
    s = min(1, 290 / im.shape[1], 410 / im.shape[0])
    if s < 1:
        ys = (np.arange(int(im.shape[0] * s)) / s).astype(int); xs = (np.arange(int(im.shape[1] * s)) / s).astype(int)
        im = im[ys][:, xs]
    over(t, im, 5, 5); tiles.append(t)
row = np.concatenate(tiles, 1)
fs = full[::2, ::2][:420 * 2 // 2]
canvas = np.zeros((max(420, fs.shape[0]), row.shape[1] + fs.shape[1], 4), np.uint8); canvas[..., :3] = 255
canvas[:420, :row.shape[1]] = row; canvas[:fs.shape[0], row.shape[1]:] = fs
canvas[..., 3] = 255
write_png(out, canvas)
