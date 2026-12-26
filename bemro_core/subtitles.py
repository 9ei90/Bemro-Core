"""Read SRT files and write SRT / ASS subtitles (Arabic and English)."""
import re
from dataclasses import dataclass


@dataclass
class Segment:
    start: float
    end: float
    text: str


_TIME = re.compile(
    r"(\d+):(\d\d):(\d\d)[,.](\d{1,3})\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d{1,3})"
)


def parse_srt(content):
    segments = []
    content = content.lstrip("\ufeff").replace("\r\n", "\n")
    for block in re.split(r"\n\s*\n", content):
        lines = block.strip().split("\n")
        for i, line in enumerate(lines):
            match = _TIME.search(line)
            if not match:
                continue
            h1, m1, s1, f1, h2, m2, s2, f2 = match.groups()
            start = int(h1) * 3600 + int(m1) * 60 + int(s1) + int(f1.ljust(3, "0")) / 1000
            end = int(h2) * 3600 + int(m2) * 60 + int(s2) + int(f2.ljust(3, "0")) / 1000
            text = " ".join(x.strip() for x in lines[i + 1:] if x.strip())
            if text and end > start:
                segments.append(Segment(start, end, text))
            break
    return sorted(segments, key=lambda s: s.start)


def cut_segments(segments, start, end):
    """Segments inside [start, end], shifted so the clip starts at zero."""
    return [
        Segment(max(s.start, start) - start, min(s.end, end) - start, s.text)
        for s in segments
        if s.end > start and s.start < end
    ]


def split_long(segments, max_words=7):
    """Split long lines into short ones, sharing the time by word count."""
    out = []
    for s in segments:
        words = s.text.split()
        step = (s.end - s.start) / max(len(words), 1)
        for i in range(0, len(words), max_words):
            part = words[i:i + max_words]
            begin = s.start + i * step
            out.append(Segment(begin, begin + len(part) * step, " ".join(part)))
    return out


def _stamp(seconds, unit, sep):
    total = max(0, round(seconds * unit))
    whole, frac = divmod(total, unit)
    width = len(str(unit)) - 1
    return whole // 3600, whole // 60 % 60, whole % 60, f"{sep}{frac:0{width}d}"


def to_srt(segments):
    def fmt(t):
        h, m, s, f = _stamp(t, 1000, ",")
        return f"{h:02d}:{m:02d}:{s:02d}{f}"

    return "\n".join(
        f"{i}\n{fmt(s.start)} --> {fmt(s.end)}\n{s.text}\n"
        for i, s in enumerate(segments, 1)
    )


def to_ass(segments, width=1080, height=1920, font="Arial", size=76):
    def fmt(t):
        h, m, s, f = _stamp(t, 100, ".")
        return f"{h}:{m:02d}:{s:02d}{f}"

    header = (
        "[Script Info]\nScriptType: v4.00+\nWrapStyle: 0\n"
        f"PlayResX: {width}\nPlayResY: {height}\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, "
        "SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
        "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,"
        f"&H00000000,-1,0,0,0,100,100,0,0,1,5,0,2,80,80,{height // 5},-1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, "
        "MarginV, Effect, Text\n"
    )
    # Braces and backslashes are commands in ASS, so keep them out of the text.
    clean = str.maketrans({"{": "(", "}": ")", "\\": "/", "\n": " "})
    return header + "".join(
        f"Dialogue: 0,{fmt(s.start)},{fmt(s.end)},Default,,0,0,0,,{s.text.translate(clean)}\n"
        for s in segments
    )
