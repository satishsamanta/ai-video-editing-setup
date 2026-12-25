"""Replace a green screen with a still background, keying frames in parallel.

The source file is only read. To check one frame first, pass an output ending in .png with --frames 1.

  python greenscreen.py "<video>" "<output.mp4>" --bg "<image>"
  python greenscreen.py "<video>" check.png --bg "<image>" --ss 12 --frames 1

If a wall or the top fold of the screen shows, hide it with --mask-top and --mask-slope:
everything above the line y = mask-top + x * mask-slope becomes background.
"""
import argparse
import multiprocessing as mp
import subprocess
import threading

import numpy as np

W = H = SIZE = None
BG = TOP = None


def init_worker(bg_path, width, height, blur, mask_top, mask_slope):
    """Load the background once per worker."""
    global W, H, SIZE, BG, TOP
    W, H, SIZE = width, height, width * height * 3
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", bg_path, "-vf",
         f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma={blur},format=rgb24",
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True,
    ).stdout
    BG = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
    TOP = None
    if mask_top > 0:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        TOP = yy < (mask_top + xx * mask_slope)


def shift_any(a, reduce):
    """One step of 8-connected dilation (np.logical_or) or erosion (np.logical_and) on a boolean array."""
    out = a.copy()
    for axis in (0, 1):
        out = reduce(reduce(out, np.roll(out, 1, axis)), np.roll(out, -1, axis))
    return out


def solid_interior(alpha):
    """Find small holes inside the person, such as dark beard hairs with green on them.

    Works at quarter size. Real background is anything connected to an area at least 36 pixels wide,
    so gaps between an arm and the body stay open while small holes get filled.
    """
    low = alpha.reshape(H // 4, 4, W // 4, 4).mean(axis=(1, 3))
    open_bg = low < 0.35
    seeds = open_bg
    for _ in range(4):
        seeds = shift_any(seeds, np.logical_and)
    reach = seeds
    for i in range(40):
        grown = shift_any(reach, np.logical_or) & open_bg
        if i % 4 == 3 and (grown == reach).all():
            reach = grown
            break
        reach = grown
    keep_open = shift_any(reach, np.logical_or)
    solid = ~keep_open
    return solid.repeat(4, 0).repeat(4, 1).astype(np.float32)


def key_frame(raw):
    f = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    m = np.maximum(r, b)
    ratio = g / np.maximum(m, 1)
    # A ratio key catches the shadowed folds of the screen as well as the lit green.
    key = np.clip((ratio - 1.06) / 0.2, 0, 1) * np.clip((g - 12) / 14, 0, 1)
    alpha = 1 - key
    if TOP is not None:
        alpha[TOP] = 0
    alpha = np.maximum(alpha, solid_interior(alpha))
    # Pull the matte in by three pixels to drop the green fringe, then soften it.
    for _ in range(3):
        a = alpha
        alpha = np.minimum.reduce([a, np.roll(a, 1, 0), np.roll(a, -1, 0), np.roll(a, 1, 1), np.roll(a, -1, 1)])
    a = alpha
    alpha = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    # Remove green spill on the subject.
    g = np.minimum(g, m)
    f[..., 1] = g
    # A clamped green edge turns yellow, so take the tint out of the thin edge band. Skin has more red and is left alone.
    band = (alpha > 0) & (alpha < 0.995)
    tint = band & (r < g * 1.12) & (g - b > 18)
    if tint.any():
        lum = (0.3 * r + 0.59 * g + 0.11 * b)[tint]
        f[tint] = f[tint] * 0.3 + lum[..., None] * 0.7
    al = alpha[..., None]
    out = f * al + BG.astype(np.float32) * (1 - al)
    return np.clip(out, 0, 255).astype(np.uint8).tobytes()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--bg", required=True, help="background image")
    ap.add_argument("--ss", type=float, default=0.0, help="start at this many seconds")
    ap.add_argument("--frames", type=int, default=0, help="stop after this many frames")
    ap.add_argument("--workers", type=int, default=5, help="parallel workers; each uses about 150 MB (default 5)")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--fps", default="30")
    ap.add_argument("--blur", type=float, default=5, help="background blur (default 5, 0 for none)")
    ap.add_argument("--mask-top", type=float, default=0, help="hide everything above this line (default off)")
    ap.add_argument("--mask-slope", type=float, default=0, help="tilt of that line, pixels down per pixel across")
    ap.add_argument("--crf", type=int, default=12, help="x264 quality (default 12)")
    args = ap.parse_args()
    if args.width % 4 or args.height % 4:
        ap.error("--width and --height must be divisible by 4")

    width, height = args.width, args.height
    size = width * height * 3
    fit = f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height}"
    dec = ["ffmpeg", "-v", "error"]
    if args.ss:
        dec += ["-ss", str(args.ss)]
    dec += ["-i", args.input, "-vf", f"fps={args.fps},{fit},format=rgb24"]
    if args.frames:
        dec += ["-frames:v", str(args.frames)]
    dec += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]

    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
           "-r", str(args.fps), "-i", "-"]
    if args.output.lower().endswith((".png", ".jpg")):
        enc += ["-frames:v", "1", args.output]
    else:
        enc += ["-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf), "-pix_fmt", "yuv420p", "-g", "15",
                args.output]

    reader = subprocess.Popen(dec, stdout=subprocess.PIPE)
    writer = subprocess.Popen(enc, stdin=subprocess.PIPE)

    # Bound the frames in flight so a fast decoder cannot fill the RAM.
    slots = threading.BoundedSemaphore(args.workers * 2)

    def frames():
        while True:
            slots.acquire()
            raw = reader.stdout.read(size)
            if len(raw) < size:
                return
            yield raw

    count = 0
    setup = (args.bg, width, height, args.blur, args.mask_top, args.mask_slope)
    with mp.Pool(args.workers, initializer=init_worker, initargs=setup) as pool:
        for out in pool.imap(key_frame, frames(), chunksize=1):
            writer.stdin.write(out)
            slots.release()
            count += 1
            if count % 100 == 0:
                print(f"{count} frames", flush=True)

    writer.stdin.close()
    if writer.wait() or reader.wait():
        raise SystemExit("FFmpeg reported an error; the output is not complete.")
    if count == 0:
        raise SystemExit("No frames were read from the input.")
    print(f"wrote {count} frames to {args.output}", flush=True)


if __name__ == "__main__":
    main()
