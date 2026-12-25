---
name: style-reference-short
description: Use when editing a video in the "reference-short" style, a fast vertical explainer with a stacked split screen, seam captions in dark boxes with one colored keyword, and full-screen graphic cutaways.
---

# Style: reference-short

Studied range: 0 to 31.15 seconds, all of it
Format: vertical 9:16, 30 fps

Use this skill when the user says "edit in reference-short style" or asks for this look. Copy the STYLE only. Never reuse the original creator's footage, voice, music, logos or exact graphics.

## 1. Quick recap
- Pacing: a layout change every 1.95 s on average (median 1.55 s, range 0.8 to 4.2 s), 29 per minute. Speech never pauses.
- Captions: 1 to 3 UPPERCASE words in a dark rounded box, one keyword colored mint or green. Sits on the split seam.
- Zooms and motion: three layouts rotate (split, full-screen graphic, full-screen face). Slow push on everything. No flashy transitions.
- SFX: very light. Only about 3 clear hits in 31 s, on graphic reveals.
- Music: not confirmed. At most a very quiet bed under the voice.

## 2. Pacing and cuts
- Average shot length: 1.95 s. Median 1.55 s. Longest 4.2 s.
- Cuts per minute: 28.9
- Silences: none left. Total silence 0 s. Sentences butt up against each other.
- Jump cut pattern: cuts are layout changes, landing on sentence or phrase starts.
- Hook speed: first full layout change at 3.27 s, but the top panel changes at about 2.3 s.
- Voice pace: 4.2 words per second.

## 3. Framing and movement
Layout rotation, in order of screen time:
1. **Split, about 55%.** Top 50% graphic or b-roll, bottom 50% talking head, medium shot, head centered, no gap or border.
2. **Full-screen graphic, about 35%.** Code card, UI, document or 3D scene.
3. **Full-screen face, about 10%.** Tight close-up, face fills the top 60%. Used for emphasis, and for the final CTA.

- Punch-in: full-screen face is about 170% of the split framing. Used 3 times in 31 s (hook payoff, a mid point, CTA).
- Slow push: 100 to 104-106% across a shot, on faces and cards.
- Shake, whip, speed ramp: none added in the edit.

## 4. Transitions
- Hard cuts only, 0 frames.
- Used on layout changes, timed to the first word of a phrase.

## 5. Captions
- Words at a time: 1 to 3, up to 2 stacked lines for a payoff (line 2 appears later and holds).
- Timing: on the spoken word, phrase replaces phrase with no gap.
- Longest hold: about 2.2 s.
- Active word: no per-word karaoke. The keyword is simply colored.
- Emphasis:
  - Mint `#2EF2B0` for names, products, tools and numbers
  - Bright green `#3CF03C` for result or payoff words (CODE, SCRATCH, WEBPAGE, FULL GUIDE)
  - Red `#E5222F`, whole phrase, for things being rejected
  - White serif bold lowercase, for one soft word (`little guy`, `whole thing`, `watching`), about 2 times in 30 s
- Casing: UPPERCASE except the serif word. No punctuation shown except quotes on a CTA word.
- Font: heavy geometric sans, Montserrat ExtraBold look. Cap height about 2.6% of frame height.
- Box: near-black at about 80% opacity, radius about 8 px at 1080 wide, snug padding. No stroke on text.
- Position by layout: split = on the seam at 48 to 50% down. Full-screen face = 70%. Full-screen UI or 3D = 62%. Full-screen card = 87 to 88%.
- Animation: quick appear, under 3 frames.
- Emojis: none.

## 6. Overlays and graphics
- Status stickers pop near the seam: red rounded square with white X for "not this", bright green rounded square with black check plus glow for "done".
- App icon sticker, white rounded tile, sits under or on the caption when a product is named.
- macOS-style window cards: traffic-light dots, tab or title, monospace text typing on with cursor. Card 90% wide, radius 16 px, on near-black `#0D0F10`.
- Logos on a grey radial spotlight, `#1E1F1D` edges.
- Oversized white arrow cursor on UI shots. Live counters in blue `#4FB8F0`.
- Panel content changes the moment the thing is named.

## 7. Color and look
- Face footage bright and clean, soft contrast.
- Graphics dark and warm-neutral. No grain, no vignette on the face.

## 8. Audio
- Voice: dominant, mean about -18 dB, tight and forward.
- Music: unconfirmed by analysis. If used, keep it about 24 dB below the voice, neutral and light.
- SFX map, 3 clear hits at 6.3, 8.9 and 19.0 s, all on graphic reveals. High-frequency ratio 0.13 to 0.19, so soft thuds or pops, not whooshes.
  - Pop or soft thud: on sticker or panel reveals, about 1 per 10 s, low volume
  - Whoosh, click, riser: none confirmed
- Search keywords: "soft pop", "ui pop", "soft thud", "interface click"

## 9. Hook
- Sees: finished, striking result in the top panel, speaker below pointing a finger up.
- Hears: the claim straight away, first word at 0.02 s.
- Pattern interrupt: red X sticker at 3.0 s, then cut to full face at 3.27 s.

## 10. Ending
- Keyword CTA: full-screen face, "COMMENT" then quoted keyword on line 2 in mint.
- Hard stop on the last word. No outro card, no fade.

## 11. Step by step recipe
1. Transcribe word by word with `tools\transcribe.py --words` and correct names by hand.
2. Remove pauses so speech is continuous.
3. Plan a layout per phrase, changing about every 2 s, using the section 3 ratios.
4. Build a graphic for each panel that shows exactly what is being said.
5. Add captions using section 5, then stickers using section 6.
6. Add sparse SFX, plus a quiet music bed only if the user wants one.
7. Render, and check the first 3 seconds against section 9.

## 12. Do not
- No fades, wipes, glitches or zoom transitions.
- No full sentences on screen, no karaoke word highlighting, no emojis.
- No more than one colored keyword per caption.
- No outro card.
