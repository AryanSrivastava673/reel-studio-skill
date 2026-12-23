"""Shared helpers. Standard library only, except transcribe()."""
import json, re, subprocess
from pathlib import Path


def ff(*args):
    """Run ffmpeg and return its log. Stops with ffmpeg's own error on failure."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-y", *map(str, args)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit("ffmpeg failed:\n" + r.stderr[-2500:])
    return r.stderr


def probe(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    d = json.loads(out)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    return {"duration": float(d["format"]["duration"]), "video": v, "audio": a}


def transcribe(audio, workspace, model="base.en", language=None, vad=False):
    """Word timings. Samples are decoded with ffmpeg because some faster-whisper / PyAV pairs fail to open files."""
    import numpy as np
    from faster_whisper import WhisperModel
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-vn", "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    samples = np.frombuffer(pcm, np.float32)
    m = WhisperModel(model, device="cpu", compute_type="int8", download_root=str(Path(workspace) / "models"))
    segs, _ = m.transcribe(samples, word_timestamps=True, language=language, vad_filter=vad)
    end = len(samples) / 16000
    return [{"t": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)}
            for s in segs for w in s.words if re.search(r"\w", w.word) and w.start < end]
