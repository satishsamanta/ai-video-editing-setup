# story-kit

Starting files for a Hindi cartoon story. Copy this folder to `projects/YYYY-MM-DD-name/`, then replace the example story, prompts and staging. The order of work and all rules are in `.claude/skills/style-hindi-kahani/SKILL.md`.

- `script/` - example story (Roman letters; write real Hindi dialogue in Devanagari), voices, image prompts and sound choices
- `scripts/` - images, voices, cutting out characters, staging, sound mix, render
- `anim/` - Remotion project with the puppet animation (run `npm install` once)

The scripts expect the copy to sit two folders below the workspace, because they read `assets/` from there. `anim/src/data.json` is made by `scripts/anim_data.py`, so the animation can't open before that has run.
