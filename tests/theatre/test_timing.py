import pytest

from cnews_tts.theatre.model import Word
from cnews_tts.theatre.playscript import parse_play
from cnews_tts.theatre.timing import speech_times


def words(text, start=100.0, step=0.5):                       # un mot toutes les 0,5 s
    return [Word(start + step * k, start + step * k + 0.4, " " + t) for k, t in enumerate(text.split())]


W = words("Tu viens ce soir ? Non, j'ai pas le temps. Dommage, on dîne tôt.")


def script(*lines):
    return parse_play("TITRE:\nSOUS-TITRE:\nCREATION:\nDEDICACE:\n== SCENE == [00:01:40]\n" + "\n".join(lines))


def test_untouched_and_split_lines():
    p = script("MARIE: Tu viens ce soir ? {V01}", "PAUL: Non, j'ai pas le temps. {V02}", "PAUL: Dommage, {V02}",
               "MARIE: on dîne tôt. {V02}")
    assert speech_times(p, W) == {(0, 0, 0): 100.0, (0, 0, 1): 102.5, (0, 0, 2): 105.0, (0, 0, 3): 105.5}


def test_corrected_and_handwritten_lines():
    p = script("MARIE: Tu viens ce soir ? {V01}", "PAUL: Absolument pas. {V02}",
               "PAUL: Bah, j'ai pas le temps. {V02}")
    t = speech_times(p, W)
    assert t[(0, 0, 1)] == pytest.approx(101.9)                # rien d'apparié : fin de « soir », mot d'avant
    assert t[(0, 0, 2)] == 103.0                               # premier mot qui correspond encore : « j'ai »


def test_no_words_falls_back_to_scene_start():
    assert speech_times(script("MARIE: Bonjour."), []) == {(0, 0, 0): 100.0}


def test_directions_are_skipped_and_every_speech_has_a_time():
    p = script("(( Un temps. ))", "MARIE: Tu viens ce soir ?", "(( Il rit. ))", "PAUL: Inventé de toutes pièces.")
    assert speech_times(p, W) == {(0, 0, 1): 100.0, (0, 0, 3): pytest.approx(101.9)}
