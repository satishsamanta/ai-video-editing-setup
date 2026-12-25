# Setup instructions for Claude

Set up this Windows computer for video editing. Talk to the user in the language they write in, in simple words. Leave Smart App Control and other Windows protection on. The user does every sign-in; never type passwords, keys or codes.

## 1. Programs

Skip what is already installed. Then open a new shell so PATH is up to date.

```powershell
winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
winget install --id Python.Python.3.12 -e
winget install --id OpenJS.NodeJS.24 -e
winget install --id Gyan.FFmpeg -e
winget install --id Google.Chrome -e
```

FFmpeg must be the Gyan **full** build, version 8 or newer: transcription uses its built-in Whisper filter.

## 2. Installer

From this folder, in the background (it downloads about 1 GB):

```powershell
py -3.12 setup.py --sounds
```

Running it again is safe: it skips what is done and continues stopped downloads. It makes the Python environment, downloads two Whisper speech models, installs the Remotion starter and the official HyperFrames and Remotion skills, downloads the sounds in `tools/sound_list.json`, and then tests every part. Add `--blender` only for 3D videos. `setup.py --check` tests again.

Fix every FAIL before saying the setup is finished. If only some sounds fail, run the command again later: Openverse has a daily limit.

## 3. With the user

1. **Images:** story videos use Meta AI, Gemini or Bing in the user's browser. Ask them to install the Claude in Chrome extension and sign in to the sites they want (`docs/2-images.md`).
2. **Codex** is optional, for hard images. It needs the ChatGPT account's Codex app.
3. **Settings:** go through "How I like my videos edited" in `CLAUDE.md` and `brand-kit/brand.md` with the user, and write down their answers.
4. **Git:** make sure nothing private is committed. `.gitignore` keeps footage, projects, exports and keys out.
5. Ask the user to start a new session in this folder, so the skills and `CLAUDE.md` load.
