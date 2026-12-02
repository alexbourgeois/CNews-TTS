"""Objets de base de la commande theatre (mots, tours de parole, répliques, scènes), heures et fichiers JSON.

Toutes les heures sont en secondes depuis le début du fichier vidéo.
"""

import dataclasses
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Word:
    start: float
    end: float
    text: str  # tel que Whisper le rend, espace de tête comprise
    doubtful: bool = False


@dataclass(frozen=True)
class Turn:
    start: float
    end: float
    voice: str  # V01, V02…


@dataclass(frozen=True)
class Line:
    start: float
    end: float
    voice: str
    text: str
    doubtful: bool = False


@dataclass(frozen=True)
class Scene:
    index: int  # à partir de 1
    start: float
    end: float


_CLOCK = re.compile(r"^\d+(:\d{1,2}){0,2}$")


def parse_clock(text: str) -> float:
    """« 01:02:03 », « 02:03 » ou « 75 » → secondes."""
    text = text.strip()
    if not _CLOCK.match(text):
        raise ValueError(f"heure illisible : {text!r} (forme attendue : HH:MM:SS, MM:SS ou un nombre de secondes)")
    seconds = 0.0
    for part in text.split(":"):
        seconds = seconds * 60 + int(part)
    return seconds


def format_clock(seconds: float) -> str:
    """Secondes → « HH:MM:SS » (secondes tronquées)."""
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def write_text_atomic(path: Path, text: str) -> None:
    """Écrit un fichier texte UTF-8 par un fichier .tmp puis os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def save_json(path: Path, items: list) -> None:
    write_text_atomic(path, json.dumps([dataclasses.asdict(x) for x in items], ensure_ascii=False, indent=0))


def load_json(path: Path, cls: type) -> list:
    return [cls(**d) for d in json.loads(path.read_text(encoding="utf-8"))]
