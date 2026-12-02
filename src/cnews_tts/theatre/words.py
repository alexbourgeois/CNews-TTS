"""Transcription mot à mot de l'audio d'un épisode, avec faster-whisper."""

from pathlib import Path
from typing import Callable

from cnews_tts.config import Config
from cnews_tts.hallucinations import is_hallucination
from cnews_tts.theatre.model import Word


def _doubtful(seg, cfg: Config) -> bool:
    t = cfg.theatre
    return (seg.avg_logprob < t.doubt_logprob or seg.compression_ratio > t.doubt_compression
            or seg.no_speech_prob > t.doubt_no_speech)


def transcribe_words(model, wav: Path, cfg: Config, offset: float = 0.0,
                     progress: Callable[[float], None] | None = None) -> tuple[list[Word], int]:
    """(mots, nombre de segments écartés par la liste noire).

    Les heures des mots sont décalées de `offset` (heure du début du wav dans la vidéo) ; `progress` reçoit la fin
    de chaque segment, en secondes du wav. Un segment à confiance faible n'est pas supprimé : ses mots sont marqués
    douteux.
    """
    segments, _info = model.transcribe(str(wav), language=cfg.language, vad_filter=True,
                                       condition_on_previous_text=False, word_timestamps=True, beam_size=5)
    words, dropped = [], 0
    for seg in segments:
        if progress:
            progress(seg.end)
        if is_hallucination(seg.text, cfg.hallucination_blacklist):
            dropped += 1
            continue
        doubtful = _doubtful(seg, cfg)
        words += [Word(round(offset + w.start, 3), round(offset + w.end, 3), w.word, doubtful)
                  for w in seg.words or []]
    return words, dropped
