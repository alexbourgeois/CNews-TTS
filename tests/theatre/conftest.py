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


# Deux segments de mots inventés, entre 0 et 30 s du wav.
SEGS = [seg(" Bonjour Marie, tu vas bien ?", [(1.0, 1.5, " Bonjour"), (1.5, 2.0, " Marie,"), (2.0, 2.3, " tu"),
                                              (2.3, 2.6, " vas"), (2.6, 3.0, " bien ?")]),
        seg(" Oui, je reste pas longtemps.", [(16.0, 16.4, " Oui,"), (16.4, 16.7, " je"), (16.7, 17.1, " reste"),
                                              (17.1, 17.4, " pas"), (17.4, 18.2, " longtemps.")],
            avg_logprob=-1.3)]


class FakeDiarizer:
    """Faux séparateur de voix : rend toujours les mêmes tours (heures du wav) et note ses appels."""

    def __init__(self, turns):
        self.turns, self.calls = list(turns), []

    def __call__(self, wav, token="", min_speakers=None, max_speakers=None):
        self.calls.append({"wav": wav, "token": token, "min_speakers": min_speakers, "max_speakers": max_speakers})
        return list(self.turns)


@pytest.fixture
def config_file(tmp_path):
    """Copie de config.toml : ses chemins étant relatifs à son dossier, les données vont sous tmp_path / "data"."""
    path = tmp_path / "config.toml"
    path.write_text((REPO / "config.toml").read_text(encoding="utf-8"), encoding="utf-8")
    return path


@pytest.fixture
def prepared(config_file, tmp_path):
    """Dossier de travail préparé par run_prepare avec les faux, distribution remplie."""
    from cnews_tts.theatre.prepare import run_prepare
    from cnews_tts.theatre.workdir import Workdir

    cfg = load_config(config_file)
    video = make_video(tmp_path, seconds=30, audio_tracks=1)
    diar = FakeDiarizer([(0.0, 15.0, "A"), (15.0, 30.0, "B")])
    assert run_prepare(cfg, video, model=FakeModel(SEGS), diarizer=diar, out=lambda s: None) == 0
    w = Workdir.for_video(cfg.theatre_dir, video)
    w.casting_toml.write_text('[voix]\nV01 = "MARIE"\nV02 = "PAUL"\n', encoding="utf-8")
    return w


def with_big_cover(video: Path) -> Path:
    """Copie de la vidéo avec une jaquette bleue 1920×1080 rangée comme piste vidéo « attached_pic »."""
    from PIL import Image

    cover = video.with_name("jaquette.jpg")
    Image.new("RGB", (1920, 1080), (0, 0, 255)).save(cover)
    out = video.with_name(video.stem + "-jaquette.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(cover), "-map", "0", "-map", "1",
                    "-c", "copy", "-disposition:v:1", "attached_pic", str(out)], check=True)
    return out
