"""La pièce et son fichier script.txt : un paragraphe par ligne, lisible et corrigeable dans n'importe quel éditeur.

    TITRE: Épisode 1                        en-tête (TITRE, SOUS-TITRE, CREATION, DEDICACE), avant toute ligne ==
    == PERSONNAGES ==                       puis « NOM, présentation » et « LIEU: La scène est… »
    == ACTE ==                              sans numéro : actes et scènes sont numérotés à l'impression
    == SCENE == [00:12:31]                  repère facultatif : heure du début de la scène dans la vidéo
    PRESENTS: Marie, Paul, puis Léa
    (( La cuisine, le soir. ))              didascalie
    PAUL (sans lever les yeux): Texte. {V01+V07 ?}   réplique ; {…} en fin de ligne : voix d'origine,
                                                     « ? » : réplique douteuse
"""

import bisect
import re
from dataclasses import dataclass, field

from cnews_tts.theatre.casting import DROP
from cnews_tts.theatre.model import Line, Scene, format_clock, parse_clock

HEADER_KEYS = ("TITRE", "SOUS-TITRE", "CREATION", "DEDICACE")
_HEADER = re.compile(r"^(TITRE|SOUS-TITRE|CREATION|DEDICACE):(?: (.*))?$")
_SECTION = re.compile(r"^==\s*(.*?)\s*==\s*(.*)$")
_KEYWORD = re.compile(r"^(PRESENTS|LIEU):(?: (.*))?$")
_SPEECH = re.compile(r"^(?P<name>[^:(\s](?:[^:(]*[^:(\s])?)(?: \((?P<cue>[^)]*)\))?:(?: (?P<rest>.*))?$")
_MARKER = re.compile(r"(?:^|\s)\{(?P<voices>V\d+(?:\+V\d+)*)?(?P<doubt>(?:(?<=\d) )?\?)?\}$")


@dataclass(frozen=True)
class Speech:
    name: str
    text: str
    cue: str = ""  # indication de jeu : « sans lever les yeux »
    voices: tuple[str, ...] = ()  # voix d'origine (V03…), gardées même après une réattribution
    doubtful: bool = False


@dataclass(frozen=True)
class Direction:
    text: str


@dataclass
class SceneBlock:
    start: float | None = None
    present: str = ""
    items: list[Speech | Direction] = field(default_factory=list)


@dataclass
class Act:
    scenes: list[SceneBlock]
    implicit: bool = False  # aucune ligne « == ACTE == » dans le fichier


@dataclass
class Play:
    title: str = ""
    subtitle: str = ""
    creation: str = ""
    dedication: str = ""
    characters: list[tuple[str, str]] = field(default_factory=list)
    place: str = ""
    acts: list[Act] = field(default_factory=list)


class ScriptError(ValueError):
    def __init__(self, line: int, message: str):
        super().__init__(f"ligne {line} : {message}")
        self.line = line


def _speech_line(s: Speech) -> str:
    cue = f" ({s.cue})" if s.cue else ""
    marker = ""
    if s.voices or s.doubtful:
        doubt = (" ?" if s.voices else "?") if s.doubtful else ""
        marker = " {" + "+".join(s.voices) + doubt + "}"
    return f"{s.name}{cue}: {s.text}{marker}"


def _item_line(item: Speech | Direction) -> str:
    return f"(( {item.text} ))" if isinstance(item, Direction) else _speech_line(item)


def format_play(play: Play) -> str:
    values = (play.title, play.subtitle, play.creation, play.dedication)
    out = [f"{key}: {value}" if value else f"{key}:" for key, value in zip(HEADER_KEYS, values)]
    if play.characters or play.place:
        out += ["", "== PERSONNAGES =="]
        out += [f"{name}, {about}" if about else name for name, about in play.characters]
        if play.place:
            out.append(f"LIEU: {play.place}")
    for act in play.acts:
        if not act.implicit:
            out += ["", "== ACTE =="]
        for scene in act.scenes:
            out += ["", "== SCENE ==" + (f" [{format_clock(scene.start)}]" if scene.start is not None else "")]
            if scene.present:
                out.append(f"PRESENTS: {scene.present}")
            items = scene.items
            if items and isinstance(items[0], Direction):
                out.append(_item_line(items[0]))
                items = items[1:]
            if items:
                out.append("")
                out += [_item_line(item) for item in items]
    return "\n".join(out) + "\n"


def _parse_speech(line: str) -> Speech | None:
    m = _SPEECH.match(line)
    if not m:
        return None
    rest = m.group("rest") or ""
    voices, doubtful = (), False
    marker = _MARKER.search(rest)
    if marker and (marker.group("voices") or marker.group("doubt")):
        voices = tuple(marker.group("voices").split("+")) if marker.group("voices") else ()
        doubtful = bool(marker.group("doubt"))
        rest = rest[:marker.start()]
    return Speech(m.group("name"), rest.strip(), (m.group("cue") or "").strip(), voices, doubtful)


def parse_play(text: str) -> Play:
    """Lit script.txt ; ScriptError (avec le numéro de ligne) sur la première ligne incorrecte."""
    play = Play()
    section = None  # None (en-tête), "PERSONNAGES", "ACTE" (entre deux scènes) ou "SCENE"
    scene: SceneBlock | None = None
    seen_section = False
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        header = _HEADER.match(line)
        if header:
            if seen_section:
                raise ScriptError(number, f"{header.group(1)}: n'est admis qu'en tête du fichier, "
                                          "avant la première ligne ==")
            attr = {"TITRE": "title", "SOUS-TITRE": "subtitle", "CREATION": "creation", "DEDICACE": "dedication"}
            setattr(play, attr[header.group(1)], (header.group(2) or "").strip())
            continue
        sec = _SECTION.match(line)
        if sec:
            seen_section = True
            name, rest = sec.group(1), sec.group(2).strip()
            if name not in ("PERSONNAGES", "ACTE", "SCENE"):
                raise ScriptError(number, f"« == {name} == » inconnu (attendu : == PERSONNAGES ==, == ACTE ==, "
                                          "== SCENE ==)")
            if name == "SCENE":
                start = None
                if rest:
                    if not (rest.startswith("[") and rest.endswith("]")):
                        raise ScriptError(number, f"repère illisible {rest!r} (forme attendue : [HH:MM:SS])")
                    try:
                        start = parse_clock(rest[1:-1])
                    except ValueError as e:
                        raise ScriptError(number, str(e)) from None
                scene = SceneBlock(start)
                if not play.acts:
                    play.acts.append(Act([], implicit=True))
                play.acts[-1].scenes.append(scene)
            elif rest:
                raise ScriptError(number, f"rien n'est attendu après « == {name} == »")
            elif name == "ACTE":
                play.acts.append(Act([]))
                scene = None
            else:
                scene = None
            section = name
            continue
        keyword = _KEYWORD.match(line)
        if section == "PERSONNAGES":
            if keyword and keyword.group(1) == "LIEU":
                play.place = (keyword.group(2) or "").strip()
            elif keyword:
                raise ScriptError(number, "PRESENTS: n'est admis que dans une scène")
            else:
                name, _, about = line.partition(", ")
                play.characters.append((name.strip(), about.strip()))
            continue
        if keyword:
            if keyword.group(1) == "LIEU":
                raise ScriptError(number, "LIEU: n'est admis que dans == PERSONNAGES ==")
            if scene is None:
                raise ScriptError(number, "PRESENTS: hors d'une scène (ajoutez d'abord une ligne == SCENE ==)")
            if scene.present:
                raise ScriptError(number, "seconde ligne PRESENTS: dans la même scène")
            scene.present = (keyword.group(2) or "").strip()
            continue
        if line.startswith("((") and line.endswith("))") and len(line) >= 4:
            if scene is None:
                raise ScriptError(number, "didascalie hors d'une scène (ajoutez d'abord une ligne == SCENE ==)")
            scene.items.append(Direction(line[2:-2].strip()))
            continue
        speech = _parse_speech(line)
        if speech is None:
            raise ScriptError(number, f"ligne non reconnue : {line[:60]!r} (réplique attendue sous la forme "
                                      "« NOM: texte », ou didascalie « (( … )) »)")
        if scene is None:
            raise ScriptError(number, "réplique hors d'une scène (ajoutez d'abord une ligne == SCENE ==)")
        scene.items.append(speech)
    return play


def build_play(lines: list[Line], scenes: list[Scene], casting: dict[str, str], title: str) -> Play:
    """Pièce brute : répliques nommées par la distribution, rangées dans les scènes provisoires, un seul acte."""
    blocks = [SceneBlock(float(int(s.start))) for s in scenes] or [SceneBlock()]
    starts = [s.start for s in scenes]
    characters: list[str] = []
    for line in lines:
        name = casting.get(line.voice, "") or line.voice
        if name == DROP:
            continue
        block = blocks[max(bisect.bisect_right(starts, line.start) - 1, 0)]
        last = block.items[-1] if block.items else None
        if isinstance(last, Speech) and last.name == name:
            voices = last.voices + ((line.voice,) if line.voice not in last.voices else ())
            block.items[-1] = Speech(name, f"{last.text} {line.text}", voices=voices,
                                     doubtful=last.doubtful or line.doubtful)
        else:
            block.items.append(Speech(name, line.text, voices=(line.voice,), doubtful=line.doubtful))
        if name not in characters:
            characters.append(name)
    return Play(title=title, characters=[(name, "") for name in characters], acts=[Act(blocks, implicit=True)])
