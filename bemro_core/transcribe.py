"""Speech to text on your own computer with faster-whisper."""
from .subtitles import Segment


def transcribe(path, model="small", language=None, to_english=False, device="auto"):
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed. Run: pip install faster-whisper"
        ) from exc
    whisper = WhisperModel(model, device=device)
    result, _ = whisper.transcribe(
        str(path),
        language=language,
        task="translate" if to_english else "transcribe",
        vad_filter=True,
    )
    return [Segment(s.start, s.end, s.text.strip()) for s in result if s.text.strip()]
