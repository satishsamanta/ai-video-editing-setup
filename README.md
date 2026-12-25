# AI Video Editing Setup

A complete setup for making videos with Claude: the software, the tools, the editing recipes, and where to get images, voices and music. It makes:

- Hindi cartoon stories (village stories, moral stories)
- 30 to 60 second Shorts and Reels
- Photo and lyric videos
- 3D cartoons (Blender)

## Install on a new computer (Windows)

1. Install the **Claude app** and sign in.
2. Put this folder on the computer, for example as `D:\video editing`.
3. Open the folder in the **Code** tab of the Claude app and send:

   > Read SETUP.md and do the full video editing setup on this computer.

Claude does the rest. You need about 5 GB of free space.

If the folder isn't on the computer yet, open any empty folder in the Code tab and send:

> Install Git, clone https://github.com/satishsamanta/ai-video-editing-setup into `D:\video editing` (or `C:\video editing` if there is no D: drive), then read its SETUP.md and do the full setup.

## What to ask for after setup

- "My video is in raw-videos. Make a 45 second Short from it."
- "Let's make a new Hindi cartoon story. Write the story first and show it to me."
- "Cut 5 good clips from this long video."

Write in any language. Claude replies in yours.

## Guides

| File | What it covers |
| --- | --- |
| [docs/1-software.md](docs/1-software.md) | What each program and tool does |
| [docs/2-images.md](docs/2-images.md) | Where and how to generate images, with ready prompts |
| [docs/3-audio.md](docs/3-audio.md) | Where to get voices, music and sound effects |
| [docs/4-story-video.md](docs/4-story-video.md) | How a cartoon story is made, and the mistakes to avoid |
| [docs/5-shorts.md](docs/5-shorts.md) | Shorts, Reels, photo and lyric videos |
| [docs/6-3d-blender.md](docs/6-3d-blender.md) | The 3D cartoon workflow |

`CLAUDE.md` holds the editing preferences. Change them to suit you, and fill in your brand in `brand-kit/brand.md`.

## What isn't included

There are no videos, characters, songs, passwords or API keys. Your footage and project folders stay out of Git.

## License

This package is under the [MIT License](LICENSE): you can use, change and share it for free.

Other people's software and sounds keep their own licenses. Remotion is not free for larger companies ([terms](https://remotion.dev/license)), and `tools/remotion-starter-src/` and `tools/hyperframes-starter/` come from their starter templates. Music and sounds under CC BY need a credit to their creator.
