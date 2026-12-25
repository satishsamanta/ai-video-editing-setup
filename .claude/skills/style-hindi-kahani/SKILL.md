---
name: style-hindi-kahani
description: Use when making or editing a Hindi cartoon story video (gaon ki kahani, moral story, "Hindi Kahaniya" style) in 16:9 - 2D village cartoon scenes, multi-character Hindi dialogue, narrator, light music bed and comic SFX. Covers writing the story, AI images, AI voices, puppet animation and the sound mix.
---

# Style: hindi-kahani

Format: horizontal 16:9, 1920x1080, 25 fps. Length 6 to 30 min.

Working files: `story-kit/`. Copy that folder to `projects/YYYY-MM-DD-name/` for each new story, then replace the example story, prompts and staging. Section 13 (puppet animation) is the way to work; sections 1 to 12 give the taste, pacing and sound. Where they disagree, section 13 and the rules at the end win.

## 1. Quick recap
- Pacing: dialogue-driven story; reference shot avg 9.2 s (median 6.2 s); ours one shot per spoken line, avg 8 s, cut on every speaker change.
- Captions: reference has none. Ours add Hindi subtitles, bottom centre, white Nirmala UI Bold 64 px, 5.5 px dark outline, speaker name above in the speaker's colour.
- Zooms and motion: reference is static puppet animation. Ours: slow push-in or pull-out (8-10 percent) on every shot, framed on the speaker's face; +9 percent punch-in that settles in 0.24 s on lines ending in "!".
- SFX: whoosh on every scene change, whoosh + chime on section change, comic boing / spit / gasp / laugh on gags, ambience bed per scene (birds, crowd, crickets, sizzle).
- Music: light cheerful bed all through, about -24 dB under voice with sidechain ducking; a mystery track only in the night/scheming scenes.

## 2. Pacing and cuts
- Story length: 45-ish lines, 5-7 minutes. Sections of 4-6 scenes each (about 60 s), each a story beat.
- Each line: 0.12-0.45 s lead-in, voice, 0.28 s tail (0.55 s at scene end, 0.85 s at section end, 2.2 s hold at the very end).
- No silences cut: AI voice has no dead air.
- Hook: reference opens with a 6 s logo sting, then straight into dialogue. Ours: 4.2 s title card (scene art + title pop) then the story.

## 3. Framing and movement
- One painted scene image per story moment; each spoken line gets its own camera framing on that image (left speaker, right speaker, centre, wide), so one image gives 2-3 "angles".
- Zoom per shot: wide 1.00-1.08, centre 1.10-1.20, speaker 1.32-1.42; alternate push-in and pull-out every other shot; 1.8 percent horizontal drift.
- Put the speaker's eyes about 35 percent from the top of the frame (`edit/focus_overrides.json` holds cx/cy per line).

## 4. Transitions
- Inside a scene: hard cut between lines.
- Scene change: 0.08 s fade to white out, 0.12 s fade from white in (a soft flash), + soft whoosh.
- Section change: 0.2 s to white, 0.35 s from white (the reference's light-burst moment), + whoosh and chime.
- Start: fade from black 0.5 s. End: fade to black 1 s.

## 5. Captions
- Full phrase at a time, split at the danda (Hindi full stop) and at ! ? , into chunks of 46 characters or less, timed by character share of the voice clip.
- Pop in: 92 to 100 percent scale in 110 ms, 60 ms fades.
- Speaker name 40 px above the line in the character's colour; narrator has no name.
- Never over faces: bottom margin 58 px; faces are kept in the upper-middle band by the framing rule.
- Title card: 150 px yellow (#FFD200) with dark red outline, scale bounce 30 -> 115 -> 100 percent; tagline in an orange box.
- Moral card at the end: a big yellow heading ("Today's lesson" in the story's language), then the Like, Subscribe, Share end card.

## 6. Overlays and graphics
- Reference: channel logo top-left and top-right on every frame, watermark bottom-left. Use the user's own brand logo there only if `brand-kit/` has one.
- Everything else lives inside the illustration (steam, sparkles, anger puffs, hearts).

## 7. Color and look
- Bright saturated daylight 2D cel shading, bold outlines, detailed painted backgrounds; night scenes deep blue with warm lantern light.
- Light vignette (PI/6) on every shot.

## 8. Audio
- Voices: edge-tts `hi-IN-MadhurNeural` (male) and `hi-IN-SwaraNeural` (female), each character a different pitch/rate (see `script/story.json` voices). Light compression, high-pass 70 Hz.
- Music: CC BY bed from `audio_search.py`, ducked with sidechain (threshold 0.03, ratio 6, release 450 ms). Switch to a mystery track for night scenes with 1.5 s fades.
- Ambience: birds 22 percent (day), crickets 45 percent (night), crowd 20 percent, sizzle 55 percent for cooking.
- SFX map: whoosh 28 percent each scene change, 55 percent each section change; chime on title, dream/idea moments; boing on comic lines; spit, gasp, crowd laugh on the matching gags.
- SFX search words: "whoosh", "magic sparkle", "comedy boing", "spit", "gasp", "laugh crowd", "crowd ambience", "crickets night", "birds", "sizzle frying".
- Master: mix at -14 LUFS with a limiter (true peak about -2 dBTP), export with `--keep-audio`.

## 9. Hook (first 3 seconds)
- Sees: bright title illustration with the title popping in. Hears: whoosh + chime, music starts.
- First cut at 4.2 s into the first story shot.

## 10. Ending
- Moral spoken by the narrator over a calm sunset scene, big moral card, then the like/share/subscribe line, 2 s hold, fade to black.

## 11. Step by step recipe for a new episode
1. Write `script/story.json`: title, voices, 6 sections, scenes with lines (`who`, `focus`, `text`) and `ambience`.
2. Character sheets with Codex (`scripts/gen_chars.ps1`), then scene images with Codex 6 at a time, attaching each scene's character sheets (`scripts/gen_rig_assets.ps1`, prompts in `script/rig_assets.json`). Ask for 1536x1024, faces in the middle band, no text.
3. Voices: `scripts/tts.py` (edge-tts, 8 parallel), writes `voice/lines.json` with durations.
4. `scripts/make_layout.py`, `scripts/build.py plan audio`, `scripts/anim_data.py`, then check a frame of every shot.
5. Preview, approval, then `scripts/render_anim.ps1` (section 13).
6. `export.py --platform youtube --keep-audio`, `qc_check.py`, `publish_pack.py`.

## 12. Do not
- No captions on faces, no text inside generated images (it comes out garbled).
- Don't reuse the reference channel's logo, characters or watermark.
- Don't let a single framing sit longer than about 12 s.

## 13. Puppet animation (background + characters on top) - the preferred way
**Standard:** start new episodes from `story-kit/`. Keep the calm idle motion and the camera rules. Run the whole checklist below plus the slim-hip rule before any preview.

The user works this way too: an empty background plate, characters placed on top, each body part moving. Steps (all in the episode folder):
1. `script/rig_assets.json` + `scripts/gen_rig_assets.ps1`: Codex makes each character in a "rig pose" (1024x1536, three-quarter view facing right, arms 20 degrees away from the body, legs apart, mouth closed, flat white background), empty background plates (1536x1024, open ground in the lower third) and props on white.
2. `scripts/rig_cut.py grid <name>` draws a coordinate grid; read the joints off it into `script/rigs.json` (neck, shoulders, elbows, hips, eyes, mouth, skin point, foot). `rig_cut.py cut` removes the white background and cuts torso, head, armF/foreF (front arm, drawn over the body), armB/foreB (back arm, behind), legL/legR (only for trousers/shorts; dhoti and saree characters walk with a bob). It warns when a part comes out too big (a cut line did not fully cross the limb).
3. `scripts/make_layout.py` writes `script/layout.json`: plate, characters (x, foot y, facing, z), props, held props (attached to a forearm, kept upright), and per-line actions: `gesture` for the speaker, `poses` for others, `walk`, `x`, `heads`, `cam` (`follow`, `focus`, zoom).
4. `scripts/anim_data.py` builds `anim/src/data.json` (timing from `edit/timeline.json`, lip-sync levels from each voice clip at 25 fps).
5. `anim/` is a Remotion project (run `npm install` in it once). `src/anim.ts` = pose rules (idle breathing, blinks every 2.4-4.6 s, head nods while speaking, gesture library: explain, explain2, point, exclaim, fist, plead, namaste, offer, stop, belly, cheer, pour, hold; walk cycle with leg swing). `src/Puppet.tsx` = layered rig with SVG mouth shapes (closed, small, mid, wide with teeth, O) and eyelids. `src/Story.tsx` = plate, props, puppets, speaker camera (zoom 1.42-1.55 on the speaker's face), white flashes.
6. Check one frame per shot: `npx remotion render src/index.ts Preview ../renders/preview --sequence` (15 s). Then `scripts/render_anim.ps1` renders 3 parts in parallel and joins them with the mix.
- Dialogue scenes: character `unit` (adult height in px) about 850-900 with feet just below the frame, so speaker shots are knee-up like the reference. Crowd/establishing scenes: unit 560-620, full bodies.

### Rigs: seamless joints, side walks, pose sprites, expression heads
Use `scripts/rig_cut2.py` (not `rig_cut.py`) with the joints of every rig written in `script/rigs2.json` (front rigs `<name>`, side rigs `side_<name>`; use `rig_cut2.py fine <image> <out>` to read coordinates off a grid).
- **Ball joints:** every joint is a chord across the limb (two points). Pivot = chord centre, r = half the chord. The child part gets a disc of radius r-6 made of rest-image pixels, and Puppet draws an outline ring (`#1a1412`, 6 px) under both pieces, so a bent elbow/shoulder never shows a gap or a hard edge. Arms are split into arm/fore/hand. Upper arms sit behind the torso and the hole they leave in the body is inpainted (`inpaint`: nearest-colour fill + 40 smoothing passes). Clamp shoulders to +-45 deg. Test every rig with the `RigTest` composition (frames 0-5 = extreme arm angles; then the walk and run strips).
- **Spec keys:** `joint`, `r`, `pivot`, `seed`/`seeds` (flood fill), `cuts` (`"parent"` = also cut from the parent, `"free"`), `poly` (region limit for an arm drawn over the body), `outline`, `color` (keep a coloured cloth like a gamcha), `clean`, `max` (warn when a part is too big), `dup` + `filter` + `offset` (far limbs = darkened copies), `discard` (remove the far leg), `extend` (continue a leg up under a saree/lungi), `inpaint`.
- **Side rigs** (`side_<name>`, Codex profile view facing right): near arm/thigh/shin/foot cut from the drawing, far limbs are copies at brightness 0.8. `walk.type` = `legs` (knee bends) or `stiff` (dhoti/saree: whole leg swings, lifted under the cloth). Walk/run cycles are periodic Catmull-Rom curves of hip, knee and foot pitch; the planted foot is locked to the ground and rootX is integrated from it, so feet never slide. Cadence is fitted to distance and duration. Rig switches front<->side at the start and end of a walk with a 2-frame squash; walking left = mirrored. Layout: `walk: {who: {from, to, frames:[a,b], run}}`.
  **Hip rule (side rigs):** never cut the thigh with a straight chord across the whole hip and never put a ball joint or ring at the hip: the seat block swings out behind and the ring arc shows. Cut the thigh on a diagonal from the crease under the seat (back) up to the front of the hip, so the whole seat stays on the torso and the thigh piece is only the leg. Pivot sits at that front point's height with the thigh's front edge tangent to a circle around it. In the thigh spec use `pivot` + `cuts` (no `joint`) + `hip: {rf, rb, back}`: a hidden extension under the torso (front half radius `rf`, outlined; back half radius `rb` in front of the `back` line, drawn as the crease outline) fills the gap when the leg swings. When the far leg continues below the seat in the drawing (trousers, shorts), give the torso a drawn seat bottom with `seat: {box, edge, erase}` (`erase` paints over leg lines left on the seat). Kurta/drape rigs: cut just under the hem or along the drawn drape edge (`"free"` cuts) and keep a dhoti's back drape static on the torso down to its own outline. Check every phase in `RigTest`: no flap, no ring arc, no gap at the front or back of the hip, no bulge in front of the belly.
- **Pose sprites** (`pose_<name>_<pose>` in `rig_assets.json`, prompts in the `pose` style): Codex full-body drawings for big gestures (cheer, plead, belly, namaste, point, shock...). `rig_cut2.py sprites` aligns each to the rig head (FFT cross-correlation over scales 0.74-1.32) and swaps the sprite head for the rig head, so lip-sync and blinks keep working (`keep_head` keeps the drawn head, e.g. shock). Puppet crossfades sprite in, then rig out (coverage never drops). Held props move to the sprite hand via `pose_hands`.
- **Expression heads** (`head_<name>_<expr>`: sad, worried, angry, surprised, stern, disgust): layout `expr`. The SVG mouth and lids are masked by the head PNG, so they stay inside the face.
- **Footsteps:** `allSteps()` in `anim.ts` (bundled with esbuild, run with node) -> `edit/steps.json`; `scripts/add_steps.py` mixes CC0 dirt-step sounds into `renders/mix_steps.wav`, which `render_anim.ps1` uses.
- **Checks (do these before showing a preview):**
  - **No white left from the drawings:** inside carts, between an arm and the body in pose sprites, around lanterns and wheels. Run `scripts/clean_white.py` (props) and `scripts/clean_sprite_white.py` (sprites; `rig_cut2.py sprites` now calls it). Check every PNG composited over magenta.
  - **Necks:** run `scripts/make_necks.py` after any re-cut. It makes `neck.png` behind the body and gives the straight neck cut of every head a soft edge, so tilted heads show no seam.
  - **Props must be held, not floating:** keep one pose through consecutive lines so held things don't jump. A story action must be visible: salt goes into the pot someone holds, a spy hides behind a tree (`fg` layer cut from the plate, drawn as a separate PNG the size of the plate).
  - **Everyone the line talks about or to is in the shot.**
  - **Framing:** `Story.tsx` `frameAround` keeps listeners fully in or out of frame, and a head-room rule keeps every head below the top edge.
  - **How to check:** use `scripts/pick_frames.py` + the `Pick` composition for frames.
- **Preview before the full render (the user wants to see it first):** `scripts/preview_reel.ps1` = one frame per shot grid + a ~30 s reel of the hard parts with sound and subtitles. Render only after the user approves.

## Could not copy
- Head turns: each rig has one front and one side head (plus expression heads); there is no three-quarter-to-front turn. Hugs and sitting poses are not possible with one standing rig.

## Final rules (they win over anything above)
- No subtitles in the story. The title card and the moral card stay.
- End card in English with icons: Like, Subscribe, Share (`anim/src/Outro.tsx`; put the channel name in `BRAND`).
- Many angles: 2 to 4 extra views of each main place (reverse, close, low, establishing) and close-ups of important things.
- For a long story make every image first, then finish only the first 2 minutes, show it, and build the rest after approval.
- Listeners only breathe. Only the speaker moves. Each arm moves as one piece.
- Check hands at the peak of every gesture and during walks, at full size.
- Full list of mistakes to avoid: `docs/4-story-video.md`.
