"""Choose which parts of a transcript make good short clips.

The score is a simple, readable set of rules, not a trained model.
"""
import re
from dataclasses import dataclass

HOOKS = (
    "why", "how", "secret", "never", "mistake", "best", "worst", "imagine",
    "ليش", "لماذا", "كيف", "سر", "أبدا", "خطأ", "غلط", "أفضل", "أسوأ", "تخيل",
)
SENTENCE_END = (".", "!", "?", "؟", "…", "۔")


@dataclass
class Clip:
    start: float
    end: float
    score: float


def score(segments):
    length = segments[-1].end - segments[0].start
    text = " ".join(s.text for s in segments)
    opening = " ".join(segments[0].text.split()[:12]).lower()
    opening_words = set(re.findall(r"\w+", opening))
    speech = sum(s.end - s.start for s in segments) / length
    points = 2.0 * min(speech, 1.0)
    points += min(len(text.split()) / length, 3.0) / 3.0
    points += 1.0 if opening_words & set(HOOKS) else 0.0
    points += 0.5 if "?" in opening or "؟" in opening else 0.0
    points += 0.3 if re.search(r"\d", opening) else 0.0
    points += 0.7 if text.rstrip().endswith(SENTENCE_END) else 0.0
    return points


def pick_clips(segments, count=3, min_len=20.0, max_len=60.0):
    """Best non-overlapping clips, returned in the order they appear."""
    found = []
    for i in range(len(segments)):
        for j in range(i, len(segments)):
            length = segments[j].end - segments[i].start
            if length > max_len:
                break
            if length >= min_len:
                found.append(
                    Clip(segments[i].start, segments[j].end, score(segments[i:j + 1]))
                )
    chosen = []
    for clip in sorted(found, key=lambda c: (-c.score, c.start)):
        if len(chosen) == count:
            break
        if all(clip.end <= c.start or clip.start >= c.end for c in chosen):
            chosen.append(clip)
    return sorted(chosen, key=lambda c: c.start)
