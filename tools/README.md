# tools

The software behind the editing workspace. You won't normally need to open this folder.

- `.venv/` - Python environment with yt-dlp
- `models/whisper/` - Whisper speech recognition models
- `transcribe.py` - makes transcripts and captions
- `audio_search.py` - finds and downloads sound effects and music, and saves the license for each
- `autocut.py` - cuts silences, filler sounds and chosen takes out of footage
- `greenscreen.py` - replaces a green screen with a still background
- `build_short.py` - builds a vertical HyperFrames short from a JSON spec
- `audio_polish.py` - cleans a voice recording and sets loudness
- `broll_search.py` - finds and downloads free stock video, and saves the license for each
- `make_clips.py` - cuts chosen ranges of a long video into separate clips
- `export.py` - names, versions and loudness-corrects a finished video into `exports/`
- `qc_check.py` - checks an export's format, loudness, silences and frames before posting
- `publish_pack.py` - gathers the cover, credits, captions and post text
- `sound_list.json` - sounds and music used so far, with their sources; `setup.py --sounds` downloads them
- `ffcommon.py` - shared code the tools above import; not run on its own
- `.keys/` - optional API keys you add yourself, such as `pexels.txt`; never backed up
- `remotion-starter/` - Remotion project for code-built video
- `hyperframes-starter/` - Hyperframes project for HTML-built video

Commands are listed in `CLAUDE.md` in the main folder.
