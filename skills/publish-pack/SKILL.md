# Prepare a video for posting

Use after an export passes `qc-check`. Tool: `tools\publish_pack.py`. It gathers the cover, credits and captions, and starts the post text.

## Steps

Set `$py` as in `CLAUDE.md`.

1. Build the pack.
   ```
   & $py "tools\publish_pack.py" "<export.mp4>" --project "<project folder>"
   ```
2. Open `publish\cover-options.jpg` and pick a cover. Good covers show a clear face or the finished result, with readable text and nothing important under the app's buttons. Then save it:
   ```
   & $py "tools\publish_pack.py" "<export.mp4>" --project "<project folder>" --cover-at 3.2
   ```
3. Read `publish\credits.txt`. Compare it with the sounds and clips actually used, and add any it missed.
4. Fill in `publish\post.md`:
   - **Title:** under 60 characters, the main keyword early, no clickbait the video doesn't deliver.
   - **Description:** line 1 repeats the hook, then what the viewer gets, then one call to action. Paste the required credits at the end.
   - **Hashtags:** 3 to 5, specific before broad.
   - Write it in the language the video is spoken in, unless the user says otherwise.
5. If `captions.srt` was copied, check it matches the final cut. A transcript made before cutting will be out of sync, so make a new one from the export instead.
6. Give the user the export path, the cover and the post text together. Posting is theirs to do unless they ask for it.

## What gets written

| File | What it is |
| --- | --- |
| `cover-options.jpg` | 8 frames with their times |
| `cover.jpg` | The chosen frame at full size |
| `credits.txt` | Required credits (CC BY) and optional ones (CC0, public domain, Pexels) |
| `captions.srt` | The newest subtitle file in the project |
| `post.md` | Title, description, hashtags and a checklist. Never overwritten once it exists. |

## Limits

- Credits are found by matching asset file names in the project's scripts. A sound that was renamed or copied under a new name is missed.
- The cover is a frame from the video. A designed cover with large text needs to be built separately.
- It doesn't post anything. Scheduling needs a connector such as Metricool, which the user would have to connect.
