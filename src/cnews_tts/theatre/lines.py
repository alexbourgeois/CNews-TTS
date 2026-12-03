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


MAX_RUN = 8  # mots d'une autre voix dans une phrase, au plus, qui prennent la voix majoritaire de la phrase


def _is_punctuation(word: Word) -> bool:
    return not any(c.isalnum() for c in word.text)


def _runs(voices: list[str], start: int, end: int) -> list[tuple[int, int]]:
    """(début, fin exclue) des suites de mots d'une même voix entre start et end."""
    runs, first = [], start
    for k in range(start + 1, end + 1):
        if k == end or voices[k] != voices[first]:
            runs.append((first, k))
            first = k
    return runs


def _sentences(words: list[Word]) -> list[tuple[int, int]]:
    bounds, start = [], 0
    for k, word in enumerate(words):
        if ends_sentence(word) or k == len(words) - 1:
            bounds.append((start, k + 1))
            start = k + 1
    return bounds


def smooth_islands(words: list[Word], voices: list[str]) -> list[str]:
    """Corrige les frontières entre voix, que la séparation des voix place souvent un ou deux mots trop tôt.

    1. Un mot fait seulement de ponctuation prend la voix du mot d'avant.
    2. Dans une phrase, les mots d'une voix minoritaire (au plus MAX_RUN à la suite) prennent la voix majoritaire :
       Whisper fait commencer un peu trop tôt le premier mot d'une phrase, qui tombe dans le tour d'avant. Une fin
       de phrase minoritaire n'est reprise que si la phrase suivante commence dans la voix majoritaire : sinon
       c'est une vraie interruption. Une phrase d'un seul mot (« Oui. ») garde sa voix.
    """
    out = list(voices)
    for k in range(1, len(words)):
        if _is_punctuation(words[k]):
            out[k] = out[k - 1]
    for start, end in _sentences(words):
        counts: dict[str, int] = {}
        for v in out[start:end]:
            counts[v] = counts.get(v, 0) + 1
        ranked = sorted(counts.values(), reverse=True)
        if len(ranked) < 2 or ranked[0] == ranked[1]:
            continue
        major = max(counts, key=counts.get)
        following = out[end] if end < len(out) else None
        for a, b in _runs(out, start, end):
            if out[a] == major or b - a > MAX_RUN:
                continue
            if b == end and following != major:
                continue
            out[a:b] = [major] * (b - a)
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
