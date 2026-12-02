"""Distribution des rôles : statistiques par voix, extraits à écouter, fichier distribution.toml, page HTML."""

import html
import tomllib
import wave
from dataclasses import dataclass
from pathlib import Path

from cnews_tts.theatre.model import Line, format_clock, write_text_atomic

DROP = "-"  # valeur qui écarte une voix (télévision dans le décor, chanson, voix off)

TEMPLATE_HEADER = """\
# Distribution des rôles. Ouvrez distribution.html pour écouter et voir chaque voix.
# - Un nom par voix, entre guillemets : V01 = "MARIE"
# - Le même nom pour deux voix les fusionne.
# - "-" écarte la voix (télévision dans le décor, chanson, voix off).
# - "" laisse la voix sous son numéro dans le script, à régler plus tard.
[voix]
"""


@dataclass(frozen=True)
class VoiceStat:
    voice: str
    seconds: float
    count: int


@dataclass(frozen=True)
class Sample:
    line: Line
    wav: str  # chemins relatifs à la page
    jpg: str


class CastingError(ValueError):
    """distribution.toml illisible ou incohérent."""


def voice_stats(lines: list[Line]) -> list[VoiceStat]:
    """Temps de parole et nombre de répliques par voix, de la plus bavarde à la plus discrète."""
    seconds: dict[str, float] = {}
    counts: dict[str, int] = {}
    for line in lines:
        seconds[line.voice] = seconds.get(line.voice, 0.0) + (line.end - line.start)
        counts[line.voice] = counts.get(line.voice, 0) + 1
    ranked = sorted(seconds, key=lambda v: (-seconds[v], v))
    return [VoiceStat(v, round(seconds[v], 3), counts[v]) for v in ranked]


def pick_samples(lines: list[Line], voice: str, n: int = 4, min_s: float = 2.0, max_s: float = 12.0) -> list[Line]:
    """Les plus longues répliques nettes de la voix, entre min_s et max_s, rendues dans l'ordre du temps ;
    complétées si besoin par les plus longues des autres."""
    own = [l for l in lines if l.voice == voice]
    by_length = sorted(own, key=lambda l: l.end - l.start, reverse=True)
    good = [l for l in by_length if not l.doubtful and min_s <= l.end - l.start <= max_s][:n]
    rest = [l for l in by_length if l not in good][: n - len(good)]
    return sorted(good + rest, key=lambda l: l.start)


def cut_wav(src: Path, start: float, end: float, out: Path) -> None:
    """Extrait [start, end] (secondes depuis le début du wav, bornées à sa durée) dans un nouveau wav."""
    with wave.open(str(src), "rb") as f:
        rate, total = f.getframerate(), f.getnframes()
        first = min(max(int(start * rate), 0), total)
        last = min(max(int(end * rate), first), total)
        f.setpos(first)
        frames = f.readframes(last - first)
        params = f.getparams()
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as g:
        g.setparams(params)
        g.writeframes(frames)


def _duration(seconds: float) -> str:
    s = round(seconds)
    return f"{s} s" if s < 60 else f"{s // 60} min {s % 60} s"


def _count(n: int) -> str:
    return f"{n} réplique" if n == 1 else f"{n} répliques"


def write_casting_template(path: Path, stats: list[VoiceStat]) -> bool:
    """Écrit distribution.toml pré-rempli ; False et rien d'écrit s'il existe déjà."""
    if path.exists():
        return False
    body = "".join(f'{s.voice} = ""    # {_duration(s.seconds)}, {_count(s.count)}\n' for s in stats)
    write_text_atomic(path, TEMPLATE_HEADER + body)
    return True


def load_casting(path: Path, voices: set[str]) -> dict[str, str]:
    """Nom donné à chaque voix ("" si aucun) ; CastingError si le fichier est illisible ou nomme une voix inconnue."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise CastingError(f"{path.name} illisible ({e}) : chaque nom s'écrit entre guillemets, "
                           f'par exemple V01 = "MARIE"') from e
    table = data.get("voix", {})
    if not isinstance(table, dict):
        raise CastingError(f"{path.name} : la section [voix] est attendue")
    for key, value in table.items():
        if key not in voices:
            known = ", ".join(sorted(voices)) or "aucune"
            raise CastingError(f"{path.name} : voix inconnue {key} (voix de cet épisode : {known})")
        if not isinstance(value, str):
            raise CastingError(f"{path.name} : {key} doit recevoir un nom entre guillemets, "
                               f'par exemple {key} = "MARIE"')
    return {v: table.get(v, "").strip() for v in voices}


_STYLE = """
body { font-family: Georgia, serif; max-width: 960px; margin: 2em auto; padding: 0 1em; color: #222; }
.avertissement { background: #fff3cd; border-left: 4px solid #d39e00; padding: .6em 1em; }
section { border-top: 1px solid #ccc; margin-top: 2em; padding-top: .5em; }
h2 { margin-bottom: .2em; } .stat { color: #666; margin-top: 0; }
.extrait { display: flex; gap: 1em; align-items: flex-start; margin: 1em 0; }
.extrait img { width: 320px; flex: none; border: 1px solid #ccc; }
.heure { color: #888; font-family: monospace; margin-right: .5em; }
audio { display: block; margin-bottom: .4em; }
"""


def write_casting_page(path: Path, stats: list[VoiceStat], samples: dict[str, list[Sample]]) -> None:
    """Page HTML autonome (sans script ni réseau) : pour chaque voix, ses extraits à écouter, images et textes."""
    esc = html.escape
    parts = [
        "<!DOCTYPE html>", '<html lang="fr"><head><meta charset="utf-8"><title>Distribution des rôles</title>',
        f"<style>{_STYLE}</style></head><body>", "<h1>Distribution des rôles</h1>",
        '<p class="avertissement">L\'image montre parfois celui qui écoute, pas celui qui parle : '
        "fiez-vous d'abord à la voix.</p>",
        "<p>Écrivez le nom de chaque voix dans <code>distribution.toml</code> (même nom pour deux voix = une seule "
        "personne ; <code>\"-\"</code> pour écarter une voix).</p>",
    ]
    for s in stats:
        parts.append(f'<section id="{esc(s.voice)}"><h2>{esc(s.voice)}</h2>'
                     f'<p class="stat">{_duration(s.seconds)} de parole, {_count(s.count)}</p>')
        for sample in samples.get(s.voice, []):
            parts.append(
                f'<div class="extrait"><img src="{esc(sample.jpg)}" alt=""><div>'
                f'<audio controls preload="none" src="{esc(sample.wav)}"></audio>'
                f'<span class="heure">{format_clock(sample.line.start)}</span>{esc(sample.line.text)}</div></div>')
        parts.append("</section>")
    parts.append("</body></html>\n")
    write_text_atomic(path, "\n".join(parts))
