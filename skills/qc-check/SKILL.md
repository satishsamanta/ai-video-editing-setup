# Check a video before posting

Use on every export before telling the user it is finished. Tool: `tools\qc_check.py`. The video is only read.

## Steps

Set `$py` as in `CLAUDE.md`.

1. Run the check with the platform the video is for.
   ```
   & $py "tools\qc_check.py" "<export.mp4>" --out "<project>\qc" --platform shorts
   ```
   Platforms: `shorts`, `reels`, `tiktok`, `reels-ad`, `youtube`, `square`.
2. Fix every FAIL and export a new version. Exit code 1 means there is at least one.
3. Read each WARN and decide. Some are fine: a held graphic shows as a frozen picture, and a planned pause shows as a silence.
4. Open `qc-sheet.jpg` and look for wrong layouts, empty panels and missing captions.
5. Open `qc-safezones.jpg`. Red areas are where the app puts its buttons, caption and username. No caption, logo or key text should sit under red. Move it and export again if it does.
6. Check by reading, because the tool can't:
   - Every name, brand and number in the captions is spelled as in the corrected script.
   - Captions match the words being said at three or four random moments.
   - The first frame works as a cover, and the first 2 seconds show the hook.
   - The call to action and any link or contact are correct.
   - No placeholder content is left, such as example.com.
7. Tell the user what passed, what was warned, and that they still need to listen once with sound on.

## What it checks

| Check | FAIL when | WARN when |
| --- | --- | --- |
| Pixel format | Not yuv420p | |
| Frame size | Wrong shape for the platform | Right shape, different size |
| Frame rate | | Variable or unusual |
| Fast start | | Index at the end of the file |
| Audio | No audio stream | Not AAC stereo at 44.1 or 48 kHz |
| Loudness | More than 2 LU from the target | 1 to 2 LU from the target |
| True peak | Above the limit | |
| Decode | Any decode error | |
| Black frames | The first frame is black | Black anywhere else |
| Frozen picture | | Still for over 2.5 s |
| Silence | | Sound starts late, over 0.6 s gaps, silent ending |
| Length | | Over the platform's usual limit |

## Settings

| Flag | Default | Notes |
| --- | --- | --- |
| `--platform` | shorts | Sets the expected size and the safe zones. |
| `--target` | -14 | Loudness target in LUFS. |
| `--peak` | -1 | True peak limit in dBTP. |

## Limits

- Safe zones are approximate and platforms move their buttons. `reels-ad` uses Meta's guide for Reels ads: top 14%, bottom 35% and 6% at each side kept clear.
- It can't read captions, judge the edit or hear the mix.
- With music under the whole video, silences never show. That is expected.
- First Video's v2 failed only on loudness. Its safe-zone sheet shows the small top labels of two panels under the top red band.
