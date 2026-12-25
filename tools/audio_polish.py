"""Clean a voice recording and set loudness. The source file is only read.

  python audio_polish.py measure "<file>"
  python audio_polish.py voice "<video or audio>" "<out.wav>"
  python audio_polish.py master "<video or audio>" "<out.mp4, .m4a or .wav>"

voice   Rumble filter, noise reduction, de-esser, light EQ and a compressor, then loudness.
        The output is audio only. Use it as the voice track in the mix.
master  Loudness only, for a finished mix. If the output is a video file, the picture is copied untouched.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import ffcommon as ff

VIDEO_TYPES = {".mp4", ".mov", ".mkv"}


def voice_chain(args):
    chain = ["highpass=f=80"]
    if args.denoise != "off":
        reduction = {"light": 8, "strong": 16}[args.denoise]
        chain.append(f"afftdn=nr={reduction}:nf=-50:tn=1")
    if not args.no_deess:
        chain.append("deesser=i=0.4")
    if not args.no_eq:
        # Take a little mud out and add a little presence.
        chain += ["equalizer=f=250:t=q:w=1:g=-2", "equalizer=f=4000:t=q:w=1.5:g=2"]
    if not args.no_compress:
        chain.append("acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=2dB")
    return ",".join(chain)


def write(source, output, filters, measured, target, peak):
    """Run the second pass and report the level before and after."""
    chain = (filters + "," if filters else "") + ff.loudnorm_filter(measured, target, peak)
    kind = Path(output).suffix.lower()
    command = ["ffmpeg", "-v", "error", "-y", "-i", str(source)]
    if kind in VIDEO_TYPES:
        command += ["-map", "0:v:0?", "-map", "0:a:0", "-c:v", "copy", "-af", chain,
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart"]
    elif kind == ".m4a":
        command += ["-map", "0:a:0", "-vn", "-af", chain, "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    elif kind == ".wav":
        command += ["-map", "0:a:0", "-vn", "-af", chain, "-c:a", "pcm_s16le", "-ar", "48000"]
    else:
        sys.exit("The output must end in .wav, .m4a, .mp4, .mov or .mkv.")
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    if subprocess.run(command + [str(output)]).returncode:
        sys.exit("FFmpeg reported an error; the output is not complete.")
    after = ff.measure_loudness(output)
    print(f"after:  {ff.describe_loudness(after)}")
    print(f"wrote {output}")
    if abs(after["input_i"] - target) > 1.0:
        print(f"WARNING: the result is more than 1 LU away from the {target} LUFS target. "
              "Loud peaks are holding it back; listen to it before using it.")


def measure(args):
    print(ff.describe_loudness(ff.measure_loudness(args.input)))


def voice(args):
    ff.refuse_source_overwrite(args.input, args.output)
    if Path(args.output).suffix.lower() in VIDEO_TYPES:
        sys.exit("voice writes audio only. End the output in .wav or .m4a.")
    print(f"before: {ff.describe_loudness(ff.measure_loudness(args.input))}")
    filters = voice_chain(args)
    measured = ff.measure_loudness(args.input, filters, args.target, args.peak)
    write(args.input, args.output, filters, measured, args.target, args.peak)


def master(args):
    ff.refuse_source_overwrite(args.input, args.output)
    measured = ff.measure_loudness(args.input, "", args.target, args.peak)
    print(f"before: {ff.describe_loudness(measured)}")
    write(args.input, args.output, "", measured, args.target, args.peak)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("measure", help="print the loudness of a file")
    check.add_argument("input")
    check.set_defaults(run=measure)

    clean = commands.add_parser("voice", help="clean a voice recording")
    clean.add_argument("input")
    clean.add_argument("output")
    clean.add_argument("--denoise", choices=["off", "light", "strong"], default="light")
    clean.add_argument("--no-deess", action="store_true", help="leave the S sounds alone")
    clean.add_argument("--no-eq", action="store_true", help="skip the EQ")
    clean.add_argument("--no-compress", action="store_true", help="skip the compressor")
    clean.add_argument("--target", type=float, default=-16.0, help="voice loudness in LUFS (default -16)")
    clean.add_argument("--peak", type=float, default=-1.5, help="true peak limit in dBTP (default -1.5)")
    clean.set_defaults(run=voice)

    final = commands.add_parser("master", help="set the loudness of a finished mix")
    final.add_argument("input")
    final.add_argument("output")
    final.add_argument("--target", type=float, default=-14.0, help="loudness in LUFS (default -14)")
    final.add_argument("--peak", type=float, default=-1.0, help="true peak limit in dBTP (default -1)")
    final.set_defaults(run=master)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
