# Find b-roll

Use when an edit needs footage to show what is being said. Tool: `tools\broll_search.py`.

## Where to look first

1. **The user's own material.** Screen recordings of their websites, apps and dashboards, product photos and client work are stronger than stock, because they are proof. Ask for them, or record a site the user owns.
2. **Graphics built for the video** with HyperFrames or Remotion.
3. **Stock**, for general scenes only: places, hands on a laptop, a shop, a city.

## Steps

Set `$py` as in `CLAUDE.md`.

1. Search. Match the orientation to the edit.
   ```
   & $py "tools\broll_search.py" search "<words>" --orientation portrait --max-seconds 30
   ```
2. Download into the project, not into `assets\`, unless the clip will be reused.
   ```
   & $py "tools\broll_search.py" download <id> --to "<project>\broll"
   ```
3. Look at a few frames before using it. Check for logos, readable faces, watermarks and text burned in.
4. Keep the `.license.json` beside the clip. `publish-pack` reads it to write the credits.

## Sources

| Source | Key | Good for | Weak for |
| --- | --- | --- | --- |
| `commons` (default) | None | Places, nature, machines, science, public events | Business, lifestyle and product scenes. Search results are often off-topic. |
| `pexels` | Free key from the user | Business, lifestyle, hands, food, city, vertical clips | Specific named places or events |

Pexels needs the user's own free API key. Ask before using it, as `CLAUDE.md` says. The user saves it as the only line of `tools\.keys\pexels.txt`. That folder is not backed up to Git. Never ask the user to paste the key into the chat.

## Licenses

- `commons` only shows CC0, public domain and CC BY. CC BY clips must be credited with the `attribution` text.
- Pexels clips are free for commercial use and need no credit. They can't be resold unedited.
- A free license covers the footage, not the people, brands or buildings in it. Avoid clips where a recognisable person appears to endorse the user's business.

## Limits

- The Pexels path could not be tested without a key. Check the first search and download when a key is added.
- Stock rarely matches a niche exactly. The user's own product footage will look better.
- Commons originals can be large and are often WebM. Convert a clip to a working file before editing if it stutters.
