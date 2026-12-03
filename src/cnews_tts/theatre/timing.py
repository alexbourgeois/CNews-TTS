"""L'heure de chaque réplique dans la vidéo, retrouvée en alignant le texte de la pièce sur les mots de mots.json.

script.txt ne garde l'heure que des scènes. Les répliques et les mots sont réduits à des suites de jetons (minuscules,
lettres et chiffres seulement) puis alignés par difflib : une réplique prend l'heure du premier de ses jetons qui
correspond encore à un mot ; sans aucun, la fin du dernier mot apparié avant elle dans la scène, sinon le début de
la scène.
"""

import difflib
import re

from cnews_tts.theatre.editing import Ref
from cnews_tts.theatre.model import Word
from cnews_tts.theatre.playscript import Play, Speech

_TOKEN = re.compile(r"[^\W_]+")


def _tokens(text: str) -> list[str]:
    """« C'est l'été ! » → ["c", "est", "l", "été"]."""
    return _TOKEN.findall(text.casefold())


def speech_times(play: Play, words: list[Word]) -> dict[Ref, float]:
    """Heure (secondes depuis le début de la vidéo) de chaque réplique de la pièce."""
    word_tokens, word_of = [], []
    for k, word in enumerate(words):
        for token in _tokens(word.text):
            word_tokens.append(token)
            word_of.append(k)
    refs: list[Ref] = []
    speech_tokens, ref_of = [], []
    for a, act in enumerate(play.acts):
        for s, scene in enumerate(act.scenes):
            for i, item in enumerate(scene.items):
                if isinstance(item, Speech):
                    refs.append((a, s, i))
                    for token in _tokens(item.text):
                        speech_tokens.append(token)
                        ref_of.append(len(refs) - 1)

    first: dict[int, int] = {}  # réplique → premier mot apparié
    last: dict[int, int] = {}  # réplique → dernier mot apparié
    matcher = difflib.SequenceMatcher(None, speech_tokens, word_tokens, autojunk=False)
    for block in matcher.get_matching_blocks():
        for k in range(block.size):
            r, w = ref_of[block.a + k], word_of[block.b + k]
            first.setdefault(r, w)
            last[r] = w

    times: dict[Ref, float] = {}
    previous_end: float | None = None  # fin du dernier mot apparié, dans la scène en cours
    previous_time, scene_key = 0.0, None
    for r, ref in enumerate(refs):
        scene = play.acts[ref[0]].scenes[ref[1]]
        if ref[:2] != scene_key:
            scene_key, previous_end = ref[:2], None
        if r in first:
            time = words[first[r]].start
        elif previous_end is not None:
            time = previous_end
        elif scene.start is not None:
            time = scene.start
        else:
            time = previous_time
        if r in last:
            previous_end = words[last[r]].end
        times[ref] = previous_time = time
    return times
