"""Séparation des voix avec pyannote (pipeline « community-1 ») et numérotation V01, V02…

Voie retenue : pyannote dans le même environnement que faster-whisper (cohabitation vérifiée), lancé après
Whisper une fois celui-ci libéré ; le son est lu en mémoire, sans le décodeur torchcodec qui demande FFmpeg en DLL.
"""

import os
import warnings
import wave
from pathlib import Path

from cnews_tts.theatre.model import Turn

PIPELINE = "pyannote/speaker-diarization-community-1"


def _read_wav(path: Path):
    """(forme d'onde torch de taille (1, n), fréquence) d'un wav mono 16 bits."""
    import numpy as np
    import torch

    with wave.open(str(path), "rb") as f:
        if f.getsampwidth() != 2:
            raise ValueError(f"{path} : wav 16 bits attendu")
        rate, channels = f.getframerate(), f.getnchannels()
        data = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
    samples = data.reshape(-1, channels).mean(axis=1).astype("float32") / 32768.0
    return torch.from_numpy(samples).unsqueeze(0), rate


def diarize(wav: Path, token: str, min_speakers: int | None = None, max_speakers: int | None = None,
            device: str = "cuda") -> list[tuple[float, float, str]]:
    """Tours de parole bruts (début, fin, étiquette), triés par début, heures relatives au début du wav.

    Les tours ne se chevauchent pas : sortie « exclusive » de pyannote, faite pour être alignée sur une
    transcription.
    Le modèle est libéré de la mémoire vidéo avant de rendre la main.
    """
    if not token:
        raise RuntimeError("Jeton Hugging Face manquant : "
                           "définissez la variable d'environnement HF_TOKEN (voir README)")
    os.environ.setdefault("PYANNOTE_METRICS_ENABLED", "0")  # pas de statistiques d'usage envoyées à pyannote
    import torch
    from pyannote.audio import Pipeline
    from pyannote.audio.pipelines.utils.hook import ProgressHook

    pipeline = Pipeline.from_pretrained(PIPELINE, token=token)
    if pipeline is None:
        raise RuntimeError(f"Modèle {PIPELINE} inaccessible : "
                           "acceptez ses conditions sur huggingface.co (voir README)")
    pipeline.to(torch.device(device))
    waveform, rate = _read_wav(wav)
    bounds = {k: v for k, v in (("min_speakers", min_speakers), ("max_speakers", max_speakers))
              if v is not None}
    try:
        with ProgressHook() as hook, warnings.catch_warnings():
            warnings.simplefilter("ignore")  # avertissements techniques de pyannote, sans intérêt ici
            output = pipeline({"waveform": waveform, "sample_rate": rate}, hook=hook, **bounds)
        exclusive = getattr(output, "exclusive_speaker_diarization", None)
        annotation = output.speaker_diarization if exclusive is None else exclusive
        turns = [(float(seg.start), float(seg.end), str(label)) for seg, label in annotation]
    finally:
        del pipeline
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    return sorted(turns)


def number_voices(raw: list[tuple[float, float, str]], offset: float = 0.0) -> list[Turn]:
    """Tours de parole avec des voix V01, V02… : V01 parle le plus longtemps ; à égalité, la première à parler.

    Les heures sont décalées de `offset` (heure du début du wav dans la vidéo).
    """
    total: dict[str, float] = {}
    first: dict[str, float] = {}
    for start, end, label in raw:
        total[label] = total.get(label, 0.0) + (end - start)
        first[label] = min(first.get(label, start), start)
    ranked = sorted(total, key=lambda label: (-total[label], first[label]))
    names = {label: f"V{k:02d}" for k, label in enumerate(ranked, 1)}
    return [Turn(round(offset + s, 3), round(offset + e, 3), names[label]) for s, e, label in sorted(raw)]
