import pytest

from cnews_tts.theatre.editing import (EditError, can_merge, menu_names, merge_with_previous, presents_names,
                                       set_speaker, set_text, speech_at, split_speech)
from cnews_tts.theatre.playscript import format_play, parse_play

SCRIPT = """TITRE: Essai
SOUS-TITRE:
CREATION:
DEDICACE:

== PERSONNAGES ==
MARIE, mère
LA MÈRE DE LÉA
LIEU: Une maison.

== SCENE == [00:00:10]
PRESENTS: Marie, puis la mère de Léa et le facteur
(( La cuisine. ))

MARIE (bas): Tu viens ? Non. {V01}
PAUL: Oui. {V02 ?}
LÉA: Bon. {V03}
(( Elle sort. ))
PAUL: Encore. {V02}
"""


def play():
    return parse_play(SCRIPT)


def test_split_keeps_markers_and_cue():
    p = play()
    assert split_speech(p, (0, 0, 1), len("Tu viens ?"), "PAUL")
    a, b = p.acts[0].scenes[0].items[1:3]
    assert (a.name, a.text, a.cue, a.voices) == ("MARIE", "Tu viens ?", "bas", ("V01",))
    assert (b.name, b.text, b.cue, b.voices) == ("PAUL", "Non.", "", ("V01",))
    assert not split_speech(p, (0, 0, 1), 0, "PAUL")              # moitié vide : rien ne change


def test_merge_joins_markers_and_doubt():
    p = play()
    merge_with_previous(p, (0, 0, 2))
    m = p.acts[0].scenes[0].items[1]
    assert (m.name, m.text, m.voices, m.doubtful) == ("MARIE", "Tu viens ? Non. Oui.", ("V01", "V02"), True)


def test_merge_keeps_second_cue_in_text():
    p = parse_play(SCRIPT.replace("PAUL: Oui.", "PAUL (fort): Oui."))
    merge_with_previous(p, (0, 0, 2))
    assert p.acts[0].scenes[0].items[1].text == "Tu viens ? Non. (fort) Oui."


def test_merge_refused_after_a_direction_or_first_speech():
    p = play()
    assert not can_merge(p, (0, 0, 1)) and not can_merge(p, (0, 0, 5)) and can_merge(p, (0, 0, 3))
    with pytest.raises(EditError):
        merge_with_previous(p, (0, 0, 5))


def test_speaker_change_keeps_voices():
    p = play()
    set_speaker(p, (0, 0, 2), "LÉA")
    assert p.acts[0].scenes[0].items[2].voices == ("V02",)


def test_typed_text_survives_save():                          # point de vigilance 1
    p = play()
    set_text(p, (0, 0, 2), "Ligne\ncollée : (oui) a: b ))")
    assert speech_at(parse_play(format_play(p)), (0, 0, 2)).text == "Ligne collée : (oui) a: b ))"
    for bad in ("", "  ", "fini {V03}", "fini {?}"):
        with pytest.raises(EditError):
            set_text(p, (0, 0, 2), bad)
    for bad in ("A:B", "A (B)", ""):
        with pytest.raises(EditError):
            set_speaker(p, (0, 0, 2), bad)


def test_stale_reference_is_refused():                        # point de vigilance 2
    p = play()
    for ref in ((0, 0, 99), (0, 5, 0), (3, 0, 0), (0, 0, 0)):  # (0, 0, 0) est une didascalie
        with pytest.raises(EditError):
            set_text(p, ref, "x")


def test_menu_names_from_presents():                          # point de vigilance 5
    assert presents_names("Marie, puis la mère de Léa et le facteur", ["MARIE", "LA MÈRE DE LÉA"]) == [
        "MARIE", "LA MÈRE DE LÉA", "LE FACTEUR"]
    assert menu_names(play(), 0, 0) == (["MARIE", "LA MÈRE DE LÉA", "LE FACTEUR"], ["PAUL", "LÉA"])
