# Where and how to generate images

| Source | When to use it | Notes |
| --- | --- | --- |
| **Meta AI** (meta.ai) | First choice for everything: characters, backgrounds, props | Makes many images at once. Keeps the face and style well, but the body can shift a little |
| **Gemini** (gemini.google.com) | When Meta AI hits its limit | Attach the character's earlier image |
| **Bing Image Creator** (bing.com/images/create) | Backgrounds, props, close-ups | One prompt at a time. Takes no reference image, so not for characters |
| **Codex** (ChatGPT) | Hard poses where the body must stay in exactly the same place | Its limit runs out quickly. Claude asks first |

The sites open in your browser, and Claude works them through the "Claude in Chrome" extension. You do the sign-in yourself.

Check each site's terms on using the images in videos that earn money.

## Many images at once with Meta AI

Don't make images one by one. Claude writes all the prompts in one `.md` file, uploads it with the reference images, and asks for everything as one ZIP. Ten images take about 3 minutes, and about ten per batch works well.

```markdown
# Image batch

Please generate ALL images below, one image per `## <name>` section, and give them back as ONE ZIP file.
Name every image exactly like its section title + `.png`. Do not skip or merge sections.

## Shared rules for every image
- Same drawing style as the attached style reference: clean bold black outlines, flat cel shading with soft gradients, bright saturated colours.
- NO text, NO letters, NO logos, NO watermark.
- Characters keep EXACTLY the same face, hair, clothes and colours as their attached sheet.
- Characters and props: completely flat plain white background, no shadow, nothing cropped.

## rig_boy
Refs: sheet_boy.png
(rig pose prompt)

## bg_village
(background prompt)
```

If you need to cut out something white or with fine edges, ask for a `flat solid MAGENTA background (#FF00FF)` instead of white.

## Images a story needs

1. **Character sheet:** the same character from the front, three-quarter and side. It fixes the face and clothes.
2. **Rig pose:** standing three-quarter view, arms 20 degrees away from the body, legs apart, mouth closed, white background. This is cut up to move the arms and legs.
3. **Side view:** for walking and running.
4. **Big poses:** arms up in joy, folded hands, pointing.
5. **Expressions:** sad, angry, worried, surprised.
6. **Empty backgrounds:** open ground in the lower part, no characters.
7. **2 to 4 angles of every place:** from behind, close, low, far.
8. **Close-ups:** important things and clues.
9. **Props and a title image.**

A tested prompt for each kind of image is under `styles` in `story-kit/script/rig_assets.json`. The character sheet prompt is in `story-kit/script/chars.json`.

## With Codex

Install ChatGPT's Codex app and sign in. Then `story-kit/scripts/gen_chars.ps1` makes the character sheets and `gen_rig_assets.ps1` makes the rest, 6 at a time, from those files. One image takes about 80 seconds.

## Checks after the images arrive

- No white background left between an arm and the body or inside a wheel. `clean_white.py` and `clean_sprite_white.py` remove it.
- No writing in the image. AI writing is often wrong, so text is added in the video.
- The face, clothes and fingers are right in every image.
