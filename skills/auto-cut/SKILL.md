# Auto-cut talking-head footage

Use when a video needs silences, filler sounds or bad takes removed. Tool: `tools\autocut.py`. The source is only read.

## Steps

Set `$py` as in `CLAUDE.md`. Put all output in the project folder.

1. Get word timing. Pass the language if you know it.
   ```
   & $py "tools\transcribe.py" "<video>" --language en --words --out "<project>\transcript"
   ```
2. Make the plan.
   ```
   & $py "tools\autocut.py" plan "<video>" --words "<project>\transcript\<name>.words.json" --out "<project>\cut\plan.json"
   ```
3. Review before rendering.
   - Read the transcript for restarted sentences and bad takes.
   - Check `possible_repeats_not_cut` in the plan. Whisper sometimes writes a word twice when it was said once, so treat these as hints and compare with the timings around them.
   - Re-run the plan with `--remove START-END` for each take to drop. The flag can be repeated. Always keep the last good take.
4. Render.
   ```
   & $py "tools\autocut.py" render "<project>\cut\plan.json" "<project>\cut\<name>-cut.mp4"
   ```
5. Check the printed result, decode the file with `ffmpeg -v error -i <file> -f null -`, and use `<name>-cut.words.json` for captions. It already matches the new timeline, so don't transcribe again.

## Settings

| Flag | Default | Change it when |
| --- | --- | --- |
| `--min-silence` | 0.3 s | Raise to 0.5 for a calmer talk. |
| `--pad` | 0.07 s | Raise to 0.12 if word endings sound clipped. |
| `--silence-db` | 28 | Lower to 22 if a noisy room hides the pauses. |
| `--filler` | sounds only | Add a habit word, such as `--filler matlab`. Check it isn't used normally. |
| `--fade-ms` (render) | 30 | Keep unless cuts click. |
| `--fps` | source | Set to match the final edit. |

## Limits

- Whisper often leaves out "um" and "uh", so some fillers will not be in the word list. Cut those with `--remove`.
- Breaths stay. They are louder than the silence threshold.
- Claude can't hear the result. Ask the user to listen to the cuts.
