"""Des mots horodatés et des tours de parole aux répliques."""

import bisect

from cnews_tts.theatre.model import Line, Turn, Word

_SENTENCE_END = (".", "?", "!", "…")


def ends_sentence(word: Word) -> bool:
    return word.text.rstrip().rstrip("»\"')").endswith(_SENTENCE_END)


def assign_voices(words: list[Word], turns: list[Turn]) -> list[str]:
    """Voix du tour qui contient le milieu de chaque mot, sinon du tour le plus proche ; « V00 » sans aucun tour."""
    if not turns:
        return ["V00"] * len(words)
    turns = sorted(turns, key=lambda t: t.start)
    starts = [t.start for t in turns]
    latest_end = []  # tour qui finit le plus tard parmi turns[:k+1], pour les tours qui se chevauchent
    for t in turns:
        latest_end.append(t if not latest_end or t.end > latest_end[-1].end else latest_end[-1])
    voices = []
    for w in words:
        mid = (w.start + w.end) / 2
        k = bisect.bisect_right(starts, mid) - 1  # dernier tour commencé avant le milieu du mot
        before = latest_end[k] if k >= 0 else None
        after = turns[k + 1] if k + 1 < len(turns) else None
        if before is not None and before.end >= mid:
            voices.append(before.voice)
        elif after is None or (before is not None and mid - before.end <= after.start - mid):
            voices.append(before.voice)
        else:
            voices.append(after.voice)
    return voices


def smooth_islands(words: list[Word], voices: list[str]) -> list[str]:
    """Un mot seul d'une autre voix au milieu d'une phrase reprend la voix de ses voisins.

    Il garde la sienne si le mot d'avant finit une phrase et que lui-même en finit une : c'est une vraie réplique
    d'un mot (« Oui. »).
    """
    out = list(voices)
    for k in range(1, len(words) - 1):
        before, here, after = voices[k - 1], voices[k], voices[k + 1]
        if before == after != here and not (ends_sentence(words[k - 1]) and ends_sentence(words[k])):
            out[k] = before
    return out


def build_lines(words: list[Word], turns: list[Turn], scene_starts: list[float], max_gap_s: float = 2.0) -> list[Line]:
    """Répliques : suites de mots d'une même voix, coupées au changement de voix, après une fin de phrase suivie
    d'un silence de plus de `max_gap_s`, et au début d'une scène."""
    if not words:
        return []
    voices = smooth_islands(words, assign_voices(words, turns))
    starts = sorted(scene_starts)
    groups: list[list[int]] = [[0]]
    for k in range(1, len(words)):
        a, b = words[k - 1], words[k]
        new_scene = bisect.bisect_right(starts, b.start) > bisect.bisect_right(starts, a.start)
        long_pause = b.start - a.end > max_gap_s and ends_sentence(a)
        if voices[k] != voices[k - 1] or long_pause or new_scene:
            groups.append([])
        groups[-1].append(k)
    return [Line(words[g[0]].start, words[g[-1]].end, voices[g[0]], "".join(words[k].text for k in g).strip(),
                 any(words[k].doubtful for k in g))
            for g in groups]
