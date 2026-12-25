# Shorts, Reels, photo and lyric videos

Size 1080x1920, 30 to 60 seconds. Text never sits on the face. Keep about 280 px free at the top and 500 px at the bottom, because the app's buttons go there.

## Talking video (tips, products)

1. Remove silences and bad takes with `autocut.py`.
2. If there is a green screen, change the background with `greenscreen.py`.
3. Clean the voice with `audio_polish.py`.
4. Change the layout about every 2 seconds: half face and half graphic, full graphic, full face. Recipes: `skills/vertical-short/` and `style-reference-short`.
5. Captions of 1 to 3 words, with one key word in colour.

Give each video a new look instead of copying the last one.

## Family and baby videos

- Pick the sweetest moments, with one laugh in slow motion.
- Slow zooms, varied transitions, a slightly warm look.
- Keep the real sound, with very light music under it.
- Large text (Nirmala UI Bold works for Hindi), floating hearts, and a like and share line at the end.

This is made with FFmpeg (`zoompan`, `xfade`, `drawtext`). Ask the family before making a child's video public.

## Photo and lyric video (shining gold lyrics)

1. Get the time of every sung word with `transcribe.py --words`, then correct the lyrics by hand.
2. Note where the face is in each photo, so the zoom stays on the face and the text stays off it.
3. In Remotion: the photos, a blurred background, shining gold text, and cuts on the beat.

Use only a song you have the rights to, or the video can get a copyright claim.

## Post text

- **YouTube:** for a mixed audience, combine Hindi and English in the title and description.
- **Instagram:** use English letters (Hinglish), because many people speak Hindi but can't read its script.
