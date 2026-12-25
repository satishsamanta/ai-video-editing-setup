# Export a finished video

Use to turn a finished render into the file that gets posted. Tool: `tools\export.py`. It names the file, picks the next version number, sets the loudness and never overwrites an export.

## Steps

Set `$py` as in `CLAUDE.md`.

1. Render the edit into the project folder, not into `exports\`. For a HyperFrames edit:
   ```
   npx hyperframes render --quality delivery --workers 3 -o "<project>\render\master.mp4"
   ```
2. Export it.
   ```
   & $py "tools\export.py" "<project>\render\master.mp4" --project <project-name> --platform shorts
   ```
   This writes `exports\<project-name>_shorts_v<N>.mp4`. A date at the front of the project name is dropped.
3. Run `qc-check` on the new file.
4. For another platform, run step 2 again with its name. A different shape needs `--fit crop` or `--fit pad`.

## Why it is fast

- If the render already fits the platform (H.264, yuv420p, right size, under 20 Mbps), the picture is copied untouched and only the audio is redone. That takes seconds and loses no quality.
- Otherwise the picture is encoded with Intel Quick Sync. In a test on this PC it took 7.8 s for a 10 s clip, against 19.3 s for x264.
- If Quick Sync stops working, it falls back to x264 by itself.

## Drafts

For a quick look, write to the project folder instead. Nothing goes to `exports\`.
```
& $py "tools\export.py" "<video>" --out "<project>\render\draft.mp4" --quality draft
```

## Settings

| Flag | Default | Notes |
| --- | --- | --- |
| `--platform` | none | `shorts`, `reels`, `tiktok` (1080x1920), `youtube` (1920x1080), `square` (1080x1080). |
| `--encoder` | auto | `copy`, `qsv` or `x264` to force one. Use `x264` when file size matters more than time. |
| `--quality` | final | `draft` is smaller and rougher, for checking only. |
| `--fit` | none | `crop` fills the frame, `pad` adds black bars. Needed only when the shape changes. |
| `--loudness` | -14 | Target in LUFS. |
| `--keep-audio` | off | Copy the audio as it is, when the mix was already mastered with `audio-polish`. |

## Using Quick Sync elsewhere

The same encoder can speed up any FFmpeg command on this PC. Replace `-c:v libx264 -preset medium -crf 18` with `-c:v h264_qsv -global_quality 20`. Lower numbers are higher quality: about 14 for working files, 20 for finals, 28 for drafts. `autocut.py` and `greenscreen.py` still use x264.

## Limits

- Quick Sync only speeds up encoding. Rendering HyperFrames or Remotion frames and keying a green screen are still CPU work.
- Quick Sync files are a little larger than x264 at the same quality. Platforms re-encode uploads, so this rarely matters.
- `--fit crop` cuts the sides off. Check captions and faces are still inside the frame.
