"""Aides communes aux tests de la commande theatre : fichiers fabriqués par ffmpeg, faux modèles."""

import dataclasses
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from cnews_tts.config import load_config

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture
def cfg(tmp_path):
    """Réglages du dépôt, avec les données (donc cfg.theatre_dir) sous tmp_path."""
    base = load_config(REPO / "config.toml")
    return dataclasses.replace(base, data_dir=tmp_path / "data", voices_dir=tmp_path / "data" / "voices")


def seg(text: str, words: list[tuple[float, float, str]], avg_logprob: float = -0.2, compression_ratio: float = 1.3,
        no_speech_prob: float = 0.01) -> SimpleNamespace:
    """Segment à la manière de faster-whisper, avec ses mots horodatés."""
    return SimpleNamespace(
        start=words[0][0] if words else 0.0, end=words[-1][1] if words else 0.0, text=text,
        words=[SimpleNamespace(start=a, end=b, word=w) for a, b, w in words],
        avg_logprob=avg_logprob, compression_ratio=compression_ratio, no_speech_prob=no_speech_prob)


class FakeModel:
    """Faux WhisperModel : rend toujours les mêmes segments et note les options de chaque appel."""

    def __init__(self, segments):
        self.segments, self.calls = list(segments), []

    def transcribe(self, path, **kw):
        self.calls.append(kw)
        duration = self.segments[-1].end if self.segments else 0.0
        return iter(self.segments), SimpleNamespace(duration=duration)


def make_video(folder: Path, seconds: float, audio_tracks: int = 1, name: str = "episode.mp4") -> Path:
    """Vidéo de test (mire testsrc) avec 0, 1 ou plusieurs pistes son (sinusoïdes de fréquences différentes)."""
    out = folder / name
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=size=320x240:rate=10:duration={seconds}"]
    for k in range(audio_tracks):
        cmd += ["-f", "lavfi", "-i", f"sine=frequency={440 + 220 * k}:sample_rate=16000:duration={seconds}"]
    cmd += ["-map", "0:v"]
    for k in range(audio_tracks):
        cmd += ["-map", f"{k + 1}:a"]
    cmd += ["-c:v", "mpeg4", "-c:a", "aac", "-shortest", str(out)]
    subprocess.run(cmd, check=True)
    return out


def two_color_video(folder: Path) -> Path:
    """6 s de vidéo : 3 s de rouge puis 3 s de bleu (un seul changement de plan, à 3 s), sans son."""
    out = folder / "deux-plans.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:size=320x240:rate=10:duration=3",
                    "-f", "lavfi", "-i", "color=c=blue:size=320x240:rate=10:duration=3",
                    "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0", "-c:v", "mpeg4", str(out)], check=True)
    return out


def sine_wav(path: Path, seconds: float, rate: int = 16000) -> Path:
    """wav mono 16 bits d'une sinusoïde."""
    import math
    import struct
    import wave

    frames = b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * i / rate)))
                      for i in range(int(seconds * rate)))
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(frames)
    return path


def solid_jpg(folder: Path, i: int, size: tuple[int, int]) -> Path:
    """Image unie (couleur qui dépend de i)."""
    from PIL import Image

    out = folder / f"img{i}.jpg"
    Image.new("RGB", size, (40 * i % 256, 90, 200 - 30 * i % 200)).save(out)
    return out
