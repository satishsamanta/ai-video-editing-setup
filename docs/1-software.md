# Software and tools

Everything here is free to use. The only paid part is the Claude plan. Remotion needs a license for larger companies.

## Software

| Name | What it does |
| --- | --- |
| **Claude (Code tab)** | Does the work: story, script, editing, rendering, checking |
| **FFmpeg** (Gyan full build) | Cutting, joining, audio mixing, export, and speech to text |
| **Remotion** | Cartoon animation, shining text, song lyrics |
| **HyperFrames** | Panels, captions, stickers and graphics for Shorts |
| **Whisper models** | Hindi and English transcripts with word-by-word timing |
| **edge-tts** | Free Hindi AI voices |
| **Python and Node.js** | The tools above run on them |
| **Google Chrome** | Remotion renders frames with it |
| **Blender and Mixamo** | Only for 3D videos |

Adobe Animate was tried too. It was slow and the look didn't improve, so it was dropped.

## Own tools in `tools/`

| Tool | What it does |
| --- | --- |
| `transcribe.py` | Speech to text and subtitles |
| `autocut.py` | Removes silences, filler sounds and bad takes |
| `greenscreen.py` | Replaces a green screen with a background |
| `audio_polish.py` | Cleans the voice and sets loudness to -14 LUFS |
| `audio_search.py` | Finds free music and sounds |
| `broll_search.py` | Finds free stock video |
| `build_short.py` | Builds a vertical (9:16) Short |
| `make_clips.py` | Cuts short clips from a long video |
| `export.py` | Saves the final file with the right name and version |
| `qc_check.py` | Checks the final video |
| `publish_pack.py` | Makes the cover, credits and post text |
| `polyhaven_get.py` | Downloads free 3D models and textures |

## The order for every video

1. A new dated folder is made in `projects/`. The original footage is never changed.
2. Cut the unwanted parts, then clean the voice.
3. Edit: panels, captions, music, sounds.
4. Show a short preview first. Render the full video after a "yes".
5. Export, check, then make the cover and post text.
