# Build a vertical talking-head short

Use for 9:16 explainers with a split screen, full-screen graphics and box captions, including the `style-reference-short` look. Tool: `tools\build_short.py`. `example.short.json` beside this file shows every panel type.

## Order of work

1. Follow `auto-cut`, then `green-screen` if the footage needs it.
2. Create the HyperFrames project in the project folder: `npx hyperframes init edit --skip-skills`. Put the speaker video and audio mix in `edit\assets\`.
3. Clean the voice with `audio-polish`, then mix the audio with FFmpeg: music about 24 dB below the voice, sparse SFX on graphic reveals. The finished mix should measure about -14 LUFS with the true peak at or below -1 dBTP; `fast-export` sets this when it writes the export. Only use licensed audio, and keep credits for CC BY tracks.
4. Correct the transcript by hand, especially names. Whisper does not know brand names.
5. Write `edit\short.json`, then build.
   ```
   & $py "tools\build_short.py" "<project>\edit\short.json"
   ```
   Fix every error and warning it prints.
6. In `edit\`, run `npx hyperframes check --json`, then look at frames with `npx hyperframes snapshot --at 1,5,9 --no-end`.
7. Render into the project with `npx hyperframes render --quality delivery --workers 3 -o "<project>\render\master.mp4"`. Then follow `fast-export` to write the named file in `exports\`, `qc-check` to check it, and `publish-pack` for the cover and credits.

## Spec format

Top level: `duration`, `video`, `audio` (optional), `colors` (optional), `speaker` (optional), `caption_font` (optional), `custom_css` (optional), `segments`, `panels`, `captions`. Paths are relative to the spec.

**Segments** set the framing from time `t` until the next segment. The first must start at 0.
- `layout`: `split` (panel on top, speaker below), `face` (close-up, no panel) or `full` (full-screen panel).
- `x`: the head's position across the source frame. Default 540.
- `ui: true` on a `full` segment puts the caption at 62% instead of near the bottom.

**Speaker** tunes the framing if a head sits differently from First Video. `anchor_y` is the head's height in the source. `split`, `face` and `full` are `[start scale, end scale, head y on screen]`.

**Captions** are `[start, "TEXT"]`, each held until the next. `*mint*` is for names and numbers, `!green!` for payoff words, `~serif~` for one soft word, and `|` starts a new line. One colored keyword per caption.

**Panels** need `type` and `start`. `end` defaults to the end of that segment. Add `sticker_at` for a green check. A panel can't start on a `face` segment.

| Type | Fields |
| --- | --- |
| `wordmark` | `text` |
| `growth` | `label` |
| `bars` | `values` from 0 to 1 |
| `tiles` | `items`: 1 to 4 of `label`, `at`, optional `image` |
| `code` | `title`, `lines`: `key`, `value`, optional `at` |
| `table` | `title`, `rows`: `left`, `right`, optional `at` |
| `pills` | `items`: `label`, `at` |
| `hub` | `center`, `nodes`: 2 or 3 of `label`, `at` |
| `search` | `query`, `results`: `title`, `url` |
| `stat` | `value`, `label` |
| `image` | `src` |
| `html` | `html`, optional `js` list of timeline lines using `tl`. Style it with top-level `custom_css`. |

Use `html` for anything specific to one client. Don't add client content to the tool itself.

## Rules

- Show only placeholder or real content the user approved, and flag placeholders when delivering.
- Use marketplace and platform names as text unless the user supplies logos they may use.
- Follow the brand kit and the preferences in `CLAUDE.md`. If a setting needed for the edit is "Not set", ask.
