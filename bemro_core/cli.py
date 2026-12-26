import argparse
import shutil
import sys
from pathlib import Path

from . import __version__
from .picker import pick_clips
from .render import SIZES, render_clip
from .subtitles import cut_segments, parse_srt, split_long, to_srt


def build_parser():
    p = argparse.ArgumentParser(
        prog="bemro-core",
        description="Turn a long video into short clips with Arabic or English subtitles.")
    p.add_argument("video", type=Path)
    p.add_argument("-o", "--output", type=Path, default=Path("clips"))
    p.add_argument("-n", "--count", type=int, default=3, help="how many clips")
    p.add_argument("--min", type=float, default=20, help="shortest clip, seconds")
    p.add_argument("--max", type=float, default=60, help="longest clip, seconds")
    p.add_argument("--ratio", choices=SIZES, default="9:16")
    p.add_argument("--fit", choices=("crop", "blur"), default="crop")
    p.add_argument("--srt", type=Path, help="use this subtitle file, skip speech to text")
    p.add_argument("--language", help="spoken language, e.g. ar or en (default: detect)")
    p.add_argument("--to-english", action="store_true", help="translate speech to English")
    p.add_argument("--model", default="small", help="Whisper model name")
    p.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    p.add_argument("--font", default="Arial")
    p.add_argument("--no-burn", action="store_true", help="only write .srt files")
    p.add_argument("--version", action="version", version=__version__)
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.video.is_file():
        parser.error(f"video not found: {args.video}")
    if args.srt and not args.srt.is_file():
        parser.error(f"subtitle file not found: {args.srt}")
    if args.srt and args.to_english:
        parser.error("--to-english works on speech, so it cannot be used with --srt")
    if args.count < 1 or args.min <= 0 or args.max < args.min:
        parser.error("check --count, --min and --max")
    if not shutil.which("ffmpeg"):
        parser.error("FFmpeg was not found. Install it from https://ffmpeg.org")
    try:
        if args.srt:
            segments = parse_srt(args.srt.read_text(encoding="utf-8-sig"))
        else:
            from .transcribe import transcribe
            print("Listening to the video...")
            segments = transcribe(args.video, args.model, args.language,
                                  args.to_english, args.device)
        clips = pick_clips(segments, args.count, args.min, args.max)
        if not clips:
            print("No clip fits. Try a smaller --min or a bigger --max.", file=sys.stderr)
            return 1
        args.output.mkdir(parents=True, exist_ok=True)
        for i, clip in enumerate(clips, 1):
            lines = split_long(cut_segments(segments, clip.start, clip.end))
            target = args.output / f"{args.video.stem}_{i:02d}.mp4"
            render_clip(args.video, target, clip.start, clip.end, lines, args.ratio,
                        args.fit, args.font, not args.no_burn)
            target.with_suffix(".srt").write_text(to_srt(lines), encoding="utf-8")
            print(f"{target}  {clip.start:.1f}s - {clip.end:.1f}s")
    except (RuntimeError, OSError, UnicodeDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0
