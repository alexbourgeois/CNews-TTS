from cnews_tts.theatre.lines import assign_voices, build_lines, smooth_islands
from cnews_tts.theatre.model import Turn, Word

T = [Turn(0.0, 3.0, "V01"), Turn(3.0, 6.0, "V02"), Turn(8.0, 20.0, "V01")]


def w(start, text, doubtful=False):
    return Word(start, start + 0.4, " " + text, doubtful)


def test_assign_nearest_turn():
    assert assign_voices([w(1.0, "a"), w(6.5, "b"), w(7.5, "c")], T) == ["V01", "V02", "V01"]
    assert assign_voices([w(1.0, "a")], []) == ["V00"]


def test_island_rejoins_sentence_but_one_word_answer_stays():
    words = [w(0.0, "Tu"), w(0.5, "viens"), w(1.0, "ce"), w(1.5, "soir ?")]
    assert smooth_islands(words, ["V01", "V01", "V02", "V01"]) == ["V01"] * 4
    words = [w(0.0, "Tu"), w(0.5, "viens ?"), w(1.0, "Oui."), w(1.5, "Bien.")]
    assert smooth_islands(words, ["V01", "V01", "V02", "V01"]) == ["V01", "V01", "V02", "V01"]


def test_build_lines():
    words = [w(0.0, "Tu"), w(0.5, "viens ?"), w(3.2, "Oui."), w(8.5, "Bien.", True), w(9.0, "On"),
             w(12.0, "y"), w(12.5, "va."), w(14.2, "Allez.")]
    lines = build_lines(words, T, scene_starts=[0.0, 14.0])
    assert [(l.voice, l.text, l.doubtful) for l in lines] == [
        ("V01", "Tu viens ?", False), ("V02", "Oui.", False),
        ("V01", "Bien. On y va.", True),      # l'écart de 3 s après « On » ne coupe pas : « On » ne finit pas une phrase
        ("V01", "Allez.", False)]             # écart de 1,3 s seulement : c'est la nouvelle scène à 14,0 qui coupe
    assert (lines[2].start, lines[2].end) == (8.5, 12.9)
    assert build_lines([], T, [0.0]) == []


def test_long_gap_after_a_sentence_cuts():
    words = [w(8.0, "Oui."), w(11.0, "Non.")]
    assert [l.text for l in build_lines(words, T, [0.0])] == ["Oui.", "Non."]
