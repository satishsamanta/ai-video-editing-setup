# Replace a green screen

Use when footage was shot on a green screen and needs a new background. Tool: `tools\greenscreen.py`. The source is only read, and the output has no sound, so the audio is mixed separately.

## Steps

Set `$py` as in `CLAUDE.md`. Put all output in the project folder.

1. Choose a background image the user has the rights to use.
2. Key single frames first, at a calm moment and at moments with hands raised or the head turned.
   ```
   & $py "tools\greenscreen.py" "<video>" "<project>\bg\check-12s.png" --bg "<image>" --ss 12 --frames 1 --workers 1
   ```
3. Look at each frame closely, especially hair, beard, ears, fingers and the top edge.
4. If a wall or the top of the screen shows, hide it with `--mask-top` and `--mask-slope`. Everything above the line `y = mask-top + x * mask-slope` becomes background. First Video used `--mask-top 55 --mask-slope 0.25`.
5. Key the whole clip. Run it in the background because it takes minutes.
   ```
   & $py "tools\greenscreen.py" "<video>" "<project>\edit\assets\speaker.mp4" --bg "<image>"
   ```
6. Check several frames of the finished file, then decode it fully to confirm it is complete.

## Settings

| Flag | Default | Notes |
| --- | --- | --- |
| `--workers` | 5 | Each uses about 150 MB. Lower it if RAM is nearly full. |
| `--width`, `--height` | 1080, 1920 | Must divide by 4. Other shapes are cropped to fit. |
| `--fps` | 30 | Match the final edit. |
| `--blur` | 5 | Background softness. 0 keeps it sharp. |
| `--crf` | 12 | Near-lossless, because this is an intermediate file. |

## Limits

- It only keys green. Footage without a green screen needs a different method.
- If the person wears green, it will be keyed out.
- If cutting silences too, run `auto-cut` first so only the kept frames are keyed.
