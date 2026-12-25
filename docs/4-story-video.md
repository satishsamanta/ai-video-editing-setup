# How a Hindi cartoon story is made

The full technical recipe for Claude is in `.claude/skills/style-hindi-kahani/SKILL.md`. Work starts from a copy of `story-kit/`.

## Steps

1. **Story:** a village story with a moral at the end. Claude writes the scenes, dialogue and voices in `script/story.json`. Read and approve it first.
2. **All images first:** characters, poses, expressions, backgrounds, angles, props ([2-images.md](2-images.md)).
3. **Cut out the characters:** `rig_cut2.py` separates the head, arms and legs. `make_necks.py` hides the neck joint.
4. **Voices:** `tts.py` makes a Hindi voice clip for every line ([3-audio.md](3-audio.md)).
5. **Staging:** who stands where, which gesture, where the camera is (`scripts/stage/part1.py`, `part2.py` ...).
6. **Timing and mix:** `make_layout.py`, `build.py plan audio`, `anim_data.py`.
7. **Animation:** in Remotion the lips follow the voice, the eyes blink, and the feet stay on the ground while walking.
8. **Preview:** finish only the first 2 minutes and show them. Build the rest after approval.
9. **Final:** `render_anim.ps1`, `export.py`, `qc_check.py`, `publish_pack.py`.

A 25 minute story takes many hours. Split images, characters, voices and rendering into separate Claude sessions, and have each one write its progress in `PLAN.md`.

## Preferences

- No subtitles. Only the title card and the moral card.
- Like, Subscribe and Share at the end, with icons.
- Light music all through, and mystery music in night and scary scenes.
- Backgrounds shouldn't repeat: 2 to 4 angles of every place.

## Mistakes not to repeat

Before showing a preview, Claude checks every shot at full size for these:

1. **White left over:** inside a cart, between an arm and the body, in wheels.
2. **Neck line:** the joint shows when the head tilts.
3. **Lump at the hip:** in side-view walks. Cut the thigh on a diagonal and put no round joint there.
4. **Floating things:** a held thing stays in the hand and doesn't jump when the line changes.
5. **Story action not visible:** the thing or person being talked about must be in the shot.
6. **Half-cut people:** everyone is fully in or fully out of the frame, with room above the head.
7. **Wrong skin colour:** a black or different patch around the mouth.
8. **Too much movement:** listeners only breathe. Only the speaker gestures.
9. **Cut hands:** check at the peak of a gesture and during walks.
