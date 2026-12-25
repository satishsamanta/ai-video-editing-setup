# AI Video Editing Workspace

This folder is my AI video editing workspace. Use this file to know where my files live and how I like my videos edited.

## Where files live

| Folder | What's in it | Rules |
| --- | --- | --- |
| `raw-videos/` | Original, unedited footage | Read-only. Never edit, rename, move, or delete. |
| `references/` | Videos a specific edit should closely match | Study these when I say "like this." |
| `inspirations/` | Loose ideas and things I like the feel of | Use for mood and taste, not exact instructions. |
| `brand-kit/` | Logos, colors, fonts, intros, outros, voice | Check before any edit that shows branding. |
| `assets/music/` | Background tracks | Only use tracks here unless I say otherwise. |
| `assets/sfx/` | Sound effects | |
| `assets/images/` | Stills, overlays, graphics | |
| `assets/fonts/` | Font files | |
| `skills/` | Reusable editing recipes (`<name>/SKILL.md`) | Check for a matching recipe before starting a task. |
| `projects/` | One sub-folder per video in progress | All working files go here. |
| `exports/` | Final rendered videos | Only finished videos. |
| `tools/` | Editing software, models, helper scripts | Don't put media here. |

## How to work

1. Start each new video by creating `projects/YYYY-MM-DD-short-name/`.
2. Never modify source footage. Work from copies or non-destructive edits, and write output to the project folder.
3. Check `brand-kit/` and `skills/` before editing, plus `references/` if I point to one.
4. Keep work-in-progress renders in the project folder. Save finished videos to `exports/` as `project-name_platform_v1.mp4`, and bump the version number instead of overwriting.
5. Ask before deleting anything.
6. Only use music, sound effects, images, and fonts I have the rights to use. If you're unsure about a file, ask.

## Tools

Run commands from this folder, after `$py = "tools\.venv\Scripts\python.exe"`. Rendering, keying and transcription run on the CPU. Where Intel Quick Sync works (`-c:v h264_qsv`), `export.py` and `make_clips.py` use it automatically; otherwise they use x264.

| Task | Command |
| --- | --- |
| Edit, convert, probe | `ffmpeg`, `ffprobe` (on PATH) |
| Download a video | `& $py -m yt_dlp --js-runtimes node -o "<folder>\%(title)s.%(ext)s" "<url>"` |
| Transcript or captions | `& $py "tools\transcribe.py" "<file>" --format srt --out "<folder>"` |
| Word-by-word timing | `& $py "tools\transcribe.py" "<file>" --words --out "<folder>"` |
| Find sound effects | `& $py "tools\audio_search.py" search sfx "<words>" --max-seconds 3` |
| Find music | `& $py "tools\audio_search.py" search music "<words>"` |
| Download a sound | `& $py "tools\audio_search.py" download <id> --to "assets\sfx"` |
| Cut silences and bad takes | `& $py "tools\autocut.py" plan "<file>" --words "<words.json>" --out "<plan.json>"`, then `render "<plan.json>" "<out.mp4>"` |
| Replace a green screen | `& $py "tools\greenscreen.py" "<file>" "<out.mp4>" --bg "<image>"` |
| Build a vertical short | `& $py "tools\build_short.py" "<project>\edit\short.json"` |
| Clean a voice track | `& $py "tools\audio_polish.py" voice "<file>" "<out.wav>"` |
| Measure or set loudness | `& $py "tools\audio_polish.py" measure "<file>"`, or `master "<file>" "<out>"` |
| Get the sounds and music used so far | `python setup.py --sounds` |
| Hindi AI voice (one line) | `& $py -m edge_tts --voice hi-IN-MadhurNeural --text "<text>" --write-media "<out.mp3>"` |
| Find b-roll video | `& $py "tools\broll_search.py" search "<words>" --orientation portrait`, then `download <id> --to "<project>\broll"` |
| Cut a long video into clips | `& $py "tools\make_clips.py" "<file>" "<clips.json>" --out "<project>\clips" --words "<words.json>" --vertical` |
| Export a finished video | `& $py "tools\export.py" "<render.mp4>" --project <name> --platform shorts` |
| Check an export | `& $py "tools\qc_check.py" "<export.mp4>" --out "<project>\qc" --platform shorts` |
| Cover, credits and post text | `& $py "tools\publish_pack.py" "<export.mp4>" --project "<project folder>"` |
| Render with Remotion | In `tools\remotion-starter`: `npx remotion render src/index.ts <CompositionId> "<out.mp4>"` |
| Render with Hyperframes | In `tools\hyperframes-starter`: `npm run check`, then `npm run render` |

- **Transcription:** `transcribe.py` uses the Whisper engine built into FFmpeg with the `large-v3-turbo-q5_0` model. Pass `--model base` for a quick draft. Language auto-detects; pass `--language hi` or similar to force it. Other models go in `tools\models\whisper` as `ggml-<name>.bin`.
- **Windows protection stays on.** Smart App Control can block unsigned programs. Run Python tools with `python -m <tool>`, since the `.exe` shims in `Scripts\` can be blocked. The `openai-whisper` package can be blocked too, so use `transcribe.py`. If something is blocked, tell me and suggest options. Never turn the protection off or try to get a blocked file past it.
- **Audio licenses:** `audio_search.py` only returns CC0, public domain, and CC BY by default, which allow commercial use and editing. Keep each `.license.json` beside its sound. CC BY sounds must be credited, using the `attribution` text in that file. Openverse allows 20 searches a minute and 200 a day.
- **Downloading videos:** Only download videos I own or have permission to use.
- **Agent skills:** The official Hyperframes and Remotion skills are in `.claude/skills/` (versions tracked in `skills-lock.json`). Start with `hyperframes` or `remotion-best-practices`.
- **Keep it free by default:** Use `audio_search.py` for sound effects and music, and `transcribe.py` for transcripts, even when a skill suggests something else. Don't sign in to HeyGen, spend HyperFrames credits, or use any paid service or API key unless I ask for it.

## Recipes

The guides in `docs/` explain where images, voices and sounds come from and how each kind of video is made. Read `docs/2-images.md` before making images and `docs/4-story-video.md` before a story video.

Read the matching recipe in `skills/` before starting this kind of work.

- **`skills/auto-cut/`:** Remove silences, filler sounds and bad takes from talking-head footage.
- **`skills/green-screen/`:** Replace a green screen with a still background.
- **`skills/vertical-short/`:** Build a 9:16 talking-head short with panels and captions from a JSON spec.
- **`skills/audio-polish/`:** Clean the voice before mixing and set the final loudness to -14 LUFS.
- **`skills/b-roll/`:** Find footage to show what is being said, from my own material first and free stock second.
- **`skills/long-to-shorts/`:** Pick the best moments of a long video and cut them into separate clips.
- **`skills/fast-export/`:** Turn a finished render into a named, versioned file in `exports/`.
- **`skills/qc-check/`:** Check every export before calling it finished.
- **`skills/publish-pack/`:** Gather the cover, credits, captions and post text for a finished video.

The usual order for a new video is `auto-cut`, `green-screen` if needed, `audio-polish`, `b-roll`, `vertical-short` or another edit, `fast-export`, `qc-check`, then `publish-pack`.

- **Stock video licenses:** `broll_search.py` shows only CC0, public domain and CC BY clips from Wikimedia Commons, and keeps a `.license.json` beside each download. Pexels needs my own free API key in `tools\.keys\pexels.txt`; ask before using it.
- **Backup:** Videos, renders, models and keys are left out of Git by `.gitignore`, so footage needs its own backup.

## Learned styles

- **style-reference-short:** Use for fast vertical explainers with a stacked split screen, seam captions in dark boxes, and full-screen graphic cutaways.
- **style-hindi-kahani:** Use for 16:9 Hindi cartoon story videos (gaon ki kahani, moral stories) made from AI images, AI Hindi voices, puppet animation and comic SFX. Copy `story-kit/` to start one.

## How I like my videos edited

These are starting settings. Change them when I state a preference. If a setting I need says "Not set," ask me instead of guessing.

- **Language:** Reply in the language I write in, in simple words, including questions and buttons. Keep the files in this folder in English.
- **Video types:** Tips and explainers, product videos, Hindi cartoon stories, family shorts.
- **Platforms:** YouTube Shorts and Reels (9:16, 1080x1920) and regular YouTube (16:9, 1920x1080).
- **Typical length:** 30 to 60 seconds for a short. Stories can run 25 to 30 minutes.
- **Editing:** Rich editing with your own judgment. Give each video a fresh look instead of repeating the last one.
- **Captions:** Text never sits on the face. Place it above or below. Story videos have no subtitles.
- **Music:** Light, kept low under speech.
- **Green screens:** Replace with a generated background.
- **Previews:** For a long video show a finished 2-minute opening first. Render the rest after I approve it.
- **Image generation:** Meta AI first. Ask me before using Codex, because its limit runs out.
- **Post text:** YouTube titles and descriptions mix Hindi and English. Instagram captions use English letters (Hinglish), not Devanagari.
- **Call to action:** Changes with each video, so ask or choose one that fits.
- **Long jobs:** Keep one session under about 30 percent context. Split images, rigs, voices and renders into separate sessions, and keep notes in the project's `PLAN.md`.
- **Brand name and handles:** Not set. Fill in `brand-kit/brand.md`.
