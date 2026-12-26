"""Cut and render clips with FFmpeg."""
import subprocess
import tempfile
from pathlib import Path

from .subtitles import to_ass

SIZES = {"9:16": (1080, 1920), "1:1": (1080, 1080), "16:9": (1920, 1080)}


def render_clip(source, target, start, end, segments, ratio="9:16", fit="crop",
                font="Arial", burn=True):
    width, height = SIZES[ratio]
    if fit == "crop":
        chain = (f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
                 f"crop={width}:{height}")
    else:  # whole picture on a blurred background
        chain = (
            "[0:v]split[a][b];"
            f"[a]scale={width // 4}:{height // 4}:force_original_aspect_ratio=increase,"
            f"crop={width // 4}:{height // 4},boxblur=8:2,scale={width}:{height}[bg];"
            f"[b]scale={width}:{height}:force_original_aspect_ratio=decrease[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2"
        )
    chain += ",setsar=1"
    with tempfile.TemporaryDirectory() as tmp:
        # FFmpeg runs inside tmp, so the filter never sees a Windows path.
        if burn and segments:
            Path(tmp, "subs.ass").write_text(
                to_ass(segments, width, height, font), encoding="utf-8")
            chain += ",ass=subs.ass"
        chain += ",format=yuv420p[v]"
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
            "-ss", f"{start:.3f}", "-t", f"{end - start:.3f}",
            "-i", str(Path(source).resolve()),
            "-filter_complex", chain, "-map", "[v]", "-map", "0:a:0?",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            str(Path(target).resolve()),
        ]
        done = subprocess.run(command, cwd=tmp, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
    if done.returncode:
        raise RuntimeError(f"FFmpeg failed: {done.stderr.strip()}")
