import shutil
import subprocess

import pytest

from bemro_core.cli import main
from bemro_core.picker import pick_clips
from bemro_core.subtitles import Segment, cut_segments, parse_srt, split_long, to_ass, to_srt


def make(n, length=5):
    return [Segment(i * length, (i + 1) * length, f"Sentence number {i}.") for i in range(n)]


def test_srt_round_trip():
    segs = [Segment(1.5, 3.25, "مرحبا بالعالم"), Segment(3661.007, 3662, "Hello")]
    assert parse_srt(to_srt(segs)) == segs


def test_srt_bom_crlf_and_multiline():
    text = "\ufeff1\r\n00:00:01,000 --> 00:00:02,000\r\none\r\ntwo\r\n\r\n"
    assert parse_srt(text) == [Segment(1, 2, "one two")]


def test_clips_respect_length_and_do_not_overlap():
    clips = pick_clips(make(40), count=4, min_len=20, max_len=40)
    assert len(clips) == 4
    assert all(20 <= c.end - c.start <= 40 for c in clips)
    assert all(a.end <= b.start for a, b in zip(clips, clips[1:]))


def test_hook_wins():
    segs = make(12)
    segs[6].text = "كيف تبدأ مشروعك؟"
    assert pick_clips(segs, count=1, min_len=20, max_len=20)[0].start == 30


def test_no_clip_when_too_short():
    assert pick_clips(make(2), min_len=20) == []
    assert pick_clips([]) == []


def test_cut_and_split():
    cut = cut_segments(make(4), 7, 12)
    assert [(s.start, s.end) for s in cut] == [(0, 3), (3, 5)]
    parts = split_long([Segment(0, 10, "a b c d e f g h i j")], 5)
    assert [(p.start, p.end) for p in parts] == [(0, 5), (5, 10)]


def test_ass_removes_commands():
    assert "{\\b1}" not in to_ass([Segment(0, 1, "{\\b1}x")])


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs FFmpeg")
@pytest.mark.parametrize("fit", ["crop", "blur"])
def test_end_to_end(tmp_path, fit):
    folder = tmp_path / "فيديو it's here"
    folder.mkdir()
    video = folder / "talk.mp4"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=10:d=12",
         "-f", "lavfi", "-i", "sine=d=12", "-pix_fmt", "yuv420p", str(video)], check=True)
    srt = folder / "talk.srt"
    srt.write_text(to_srt([Segment(1, 5, "كيف تعمل مقاطع قصيرة؟"),
                           Segment(5, 9, "Short clips in 3 steps.")]), encoding="utf-8")
    out = folder / "out"
    assert main([str(video), "--srt", str(srt), "--min", "5", "--max", "9",
                 "--fit", fit, "-o", str(out)]) == 0
    info = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
         "-of", "csv=p=0", str(out / "talk_01.mp4")], capture_output=True, text=True).stdout
    assert "video,1080,1920" in info and "audio" in info
    assert abs(float(info.split()[-1]) - 8) < 0.3
    assert (out / "talk_01.srt").exists()


def test_missing_video():
    with pytest.raises(SystemExit):
        main(["nothing.mp4"])
