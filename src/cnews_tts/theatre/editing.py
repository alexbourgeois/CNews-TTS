"""Opérations de l'éditeur sur la pièce : texte et personnage d'une réplique, coupe, fusion, menus de personnages.

Une réplique ou une didascalie se désigne par une référence (acte, scène, élément), indices à partir de 0 dans
play.acts, act.scenes et scene.items. Toute opération impossible lève EditError, avec un message pour l'utilisateur.
"""

import dataclasses
import re

from cnews_tts.theatre.playscript import _MARKER, Direction, Play, SceneBlock, Speech

Ref = tuple[int, int, int]

_RESERVED = {"TITRE", "SOUS-TITRE", "CREATION", "DEDICACE", "PRESENTS", "LIEU"}
_JOINERS = re.compile(r"(?:^|\s)(?:puis|et)(?=\s|$)", re.IGNORECASE)


class EditError(ValueError):
    """Opération refusée ; le message s'adresse à l'utilisateur."""


def _clean(text: str) -> str:
    """Retours à la ligne et tabulations → une espace ; espaces de bord retirées."""
    return re.sub(r"[\r\n\t]+", " ", str(text)).strip()


def _scene(play: Play, act: int, scene: int) -> SceneBlock:
    if not (0 <= act < len(play.acts) and 0 <= scene < len(play.acts[act].scenes)):
        raise EditError("cette scène n'existe plus : la page va se remettre à jour")
    return play.acts[act].scenes[scene]


def item_at(play: Play, ref: Ref) -> Speech | Direction:
    act, scene, index = ref
    items = _scene(play, act, scene).items
    if not 0 <= index < len(items):
        raise EditError("cet élément n'existe plus : la page va se remettre à jour")
    return items[index]


def speech_at(play: Play, ref: Ref) -> Speech:
    item = item_at(play, ref)
    if not isinstance(item, Speech):
        raise EditError("une réplique était attendue à cet endroit : la page va se remettre à jour")
    return item


def _put(play: Play, ref: Ref, item: Speech | Direction) -> None:
    play.acts[ref[0]].scenes[ref[1]].items[ref[2]] = item


def _check_name(name: str) -> str:
    name = _clean(name)
    if not name:
        raise EditError("le nom du personnage est vide")
    if ":" in name or "(" in name:
        raise EditError("un nom de personnage ne peut contenir ni « : » ni « ( »")
    if name.upper() in _RESERVED or name.startswith("=="):
        raise EditError(f"« {name} » est un mot réservé du fichier : choisissez un autre nom")
    return name


def _check_speech_text(text: str) -> str:
    text = _clean(text)
    if not text:
        raise EditError("pour retirer une réplique, réunissez-la à la précédente avec Supprimer")
    marker = _MARKER.search(text)
    if marker and (marker.group("voices") or marker.group("doubt")):
        raise EditError("un texte ne peut pas finir par {…}")
    return text


def set_text(play: Play, ref: Ref, text: str) -> None:
    """Nouveau texte d'une réplique ; voix et doute inchangés (le « ? » parle du son, pas du texte)."""
    speech = speech_at(play, ref)
    _put(play, ref, dataclasses.replace(speech, text=_check_speech_text(text)))


def set_speaker(play: Play, ref: Ref, name: str) -> None:
    """Donne la réplique à un autre personnage ; ses repères de voix ne changent pas."""
    speech = speech_at(play, ref)
    _put(play, ref, dataclasses.replace(speech, name=_check_name(name)))


def split_speech(play: Play, ref: Ref, offset: int, name: str) -> bool:
    """Coupe la réplique après `offset` caractères ; la suite est dite par `name`. False si une moitié serait vide."""
    speech = speech_at(play, ref)
    name = _check_name(name)
    offset = int(offset)
    first, second = speech.text[:offset].strip(), speech.text[offset:].strip()
    if offset <= 0 or not first or not second:
        return False
    items = play.acts[ref[0]].scenes[ref[1]].items
    items[ref[2]:ref[2] + 1] = [dataclasses.replace(speech, text=first),
                                dataclasses.replace(speech, name=name, text=second, cue="")]
    return True


def can_merge(play: Play, ref: Ref) -> bool:
    """Vrai si l'élément juste au-dessus, dans la même scène, est une réplique."""
    try:
        speech_at(play, ref)
    except EditError:
        return False
    return ref[2] > 0 and isinstance(play.acts[ref[0]].scenes[ref[1]].items[ref[2] - 1], Speech)


def merge_with_previous(play: Play, ref: Ref) -> None:
    """La réplique rejoint celle d'avant : texte ajouté à la fin, voix réunies, douteuse si l'une l'était."""
    b = speech_at(play, ref)
    if not can_merge(play, ref):
        raise EditError("rien à réunir au-dessus : première réplique de la scène ou didascalie juste avant")
    items = play.acts[ref[0]].scenes[ref[1]].items
    a = items[ref[2] - 1]
    text = a.text + " " + (f"({b.cue}) " if b.cue else "") + b.text
    voices = a.voices + tuple(v for v in b.voices if v not in a.voices)
    items[ref[2] - 1:ref[2] + 1] = [dataclasses.replace(a, text=text, voices=voices,
                                                        doubtful=a.doubtful or b.doubtful)]


def presents_names(present: str, known: list[str]) -> list[str]:
    """Noms de la ligne des présents, reconnus parmi `known` sans tenir compte des majuscules, sinon en capitales."""
    by_key = {}
    for name in known:
        by_key.setdefault(name.casefold(), name)
    names: list[str] = []
    for chunk in present.split(","):
        for part in _JOINERS.split(chunk):
            part = _clean(part)
            if not part:
                continue
            name = by_key.get(part.casefold(), part.upper())
            if name not in names:
                names.append(name)
    return names


def known_names(play: Play) -> list[str]:
    """Noms de la page des personnages, puis ceux des répliques de la pièce, sans doublon."""
    names: list[str] = []
    speeches = (i.name for a in play.acts for s in a.scenes for i in s.items if isinstance(i, Speech))
    for name in [n for n, _ in play.characters] + list(speeches):
        if name and name not in names:
            names.append(name)
    return names


def menu_names(play: Play, act: int, scene: int) -> tuple[list[str], list[str]]:
    """(présents de la scène, autres personnages) pour le menu des noms."""
    known = known_names(play)
    present = presents_names(_scene(play, act, scene).present, known)
    return present, [n for n in known if n not in present]
