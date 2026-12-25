# Turn a long video into shorts

Use when one long recording should become several short clips. Tool: `tools\make_clips.py`. The source is only read.

## Steps

Set `$py` as in `CLAUDE.md`. Put all output in the project folder.

1. Get word timing for the whole video. Use `--model base` first if it is over 20 minutes and time matters.
   ```
   & $py "tools\transcribe.py" "<video>" --words --out "<project>\transcript"
   & $py "tools\transcribe.py" "<video>" --format srt --out "<project>\transcript"
   ```
2. Read the transcript and choose the moments. A good clip:
   - Makes sense alone, with no "as I said earlier".
   - Opens on a claim, a question or a number, within the first sentence.
   - Makes one point and ends on a finished thought.
   - Runs 20 to 60 seconds.
3. Show the user the list with times, the opening line of each and why it was picked. Wait for their choice.
4. Write `<project>\clips\clips.json`. Take `start` from the first word's start minus 0.1 s, and `end` from the last word's end plus 0.15 s.
   ```json
   [{"name": "pricing-mistake", "start": 124.3, "end": 158.0, "x": 0.5}]
   ```
5. Cut them.
   ```
   & $py "tools\make_clips.py" "<video>" "<project>\clips\clips.json" --out "<project>\clips" --words "<project>\transcript\<name>.words.json" --vertical
   ```
6. Treat each clip as its own video: `auto-cut` for pauses, then `vertical-short`, `audio-polish`, `fast-export` and `qc-check`. Each clip's `.words.json` already matches it.

## Settings

| Flag or field | Default | Notes |
| --- | --- | --- |
| `--vertical` | off | Crops a wide video to 1080x1920. A video that is already vertical is left as it is. |
| `x` (per clip) | 0.5 | Where the crop sits across a wide frame, 0 left to 1 right. Find the speaker in a frame first. |
| `--words` | none | Writes shifted word timings for each clip. |
| `--encoder` | auto | Quick Sync, or x264 if it isn't available. |

## Limits

- The crop is fixed for the whole clip. If the speaker moves across the frame, split the clip or pick a wider `x`.
- With two people on screen, one crop can't hold both. Use a stacked split layout instead.
- Whisper's timings can be off by a few frames. Check the first and last word of each clip aren't clipped.
- Clips are large working files. Ask before deleting them once the shorts are exported.
