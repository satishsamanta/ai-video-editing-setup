# Clean the voice and set loudness

Use on every talking video: once on the voice before mixing, and once on the finished mix. Tool: `tools\audio_polish.py`. The source is only read.

## Steps

Set `$py` as in `CLAUDE.md`. Put all output in the project folder.

1. Measure what you have.
   ```
   & $py "tools\audio_polish.py" measure "<video or audio>"
   ```
2. Clean the voice. Use the cut video from `auto-cut` as the input, so the voice matches the final timeline.
   ```
   & $py "tools\audio_polish.py" voice "<project>\cut\<name>-cut.mp4" "<project>\audio\voice.wav"
   ```
3. Mix with FFmpeg, using `voice.wav` as the voice. Keep music about 24 dB below the voice and sound effects sparse.
4. Set the final loudness. Either master the mix file here, or let `fast-export` do it when it writes the export. Don't do both.
   ```
   & $py "tools\audio_polish.py" master "<project>\audio\mix-raw.m4a" "<project>\edit\assets\mix.m4a"
   ```
5. Read the "after" line. It should be within 1 LU of the target with the true peak at or below the limit.

## Settings

| Flag | Default | Change it when |
| --- | --- | --- |
| `--denoise` (voice) | light | `strong` for a fan, AC or street noise. `off` for a clean studio recording. |
| `--no-deess` (voice) | off | The S sounds start to lisp. |
| `--no-eq` (voice) | off | The voice was already treated, or sounds thin afterwards. |
| `--no-compress` (voice) | off | The voice already sounds squashed. |
| `--target` | -16 voice, -14 master | A platform asks for something else. -14 LUFS suits YouTube, Instagram and TikTok. |
| `--peak` | -1.5 voice, -1 master | Rarely. |

## What the voice chain does

Rumble filter at 80 Hz, noise reduction, de-esser, a small cut at 250 Hz and lift at 4 kHz, a 3:1 compressor, then loudness. The loudness step measures first and applies one steady gain change, so the level does not pump.

## Limits

- Noise reduction removes steady noise such as hiss, fans and hum. It does not remove echo, traffic bursts or other voices.
- `strong` can make a voice sound watery. Compare it with `light`.
- Claude can't hear the result. Ask the user to listen to `voice.wav` before mixing.
- First Video's export measured -10.5 LUFS with a range of 1.3 LU: too loud and very compressed. Mastering it brought it to -14.0 LUFS.
