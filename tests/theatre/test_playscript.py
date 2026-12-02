import pytest

from cnews_tts.theatre.model import Line, Scene
from cnews_tts.theatre.playscript import (Act, Direction, Play, SceneBlock, ScriptError, Speech, build_play,
                                          format_play, parse_play)

SAMPLE = '''TITRE: Épisode 1
SOUS-TITRE:
CREATION:
DEDICACE:

== PERSONNAGES ==
MARIE, mère de famille
LE JUGE
LIEU: La scène est dans une maison.

== ACTE ==

== SCENE == [00:12:31]
PRESENTS: Marie, puis le juge
(( La cuisine, le soir. ))

MARIE: Ils ont dit : sept heures (au plus tard). {V03}
LE JUGE (sans lever les yeux): Une accolade {ici} reste du texte. {V01+V07 ?}
(( Il sort. ))
MARIE: Ajoutée à la main.

== SCENE ==
'''


def test_roundtrip_and_model():
    play = parse_play(SAMPLE)
    assert format_play(play) == SAMPLE
    scene = play.acts[0].scenes[0]
    assert (play.title, play.place, play.characters) == (
        "Épisode 1", "La scène est dans une maison.", [("MARIE", "mère de famille"), ("LE JUGE", "")])
    assert scene.start == 751.0 and scene.present == "Marie, puis le juge"
    assert scene.items[0] == Direction("La cuisine, le soir.")
    assert scene.items[1] == Speech("MARIE", "Ils ont dit : sept heures (au plus tard).", voices=("V03",))
    assert scene.items[2] == Speech("LE JUGE", "Une accolade {ici} reste du texte.", "sans lever les yeux",
                                    ("V01", "V07"), True)
    assert scene.items[3] == Direction("Il sort.")
    assert scene.items[4] == Speech("MARIE", "Ajoutée à la main.")
    assert play.acts[0].scenes[1] == SceneBlock() and not play.acts[0].implicit


def test_no_act_line_means_implicit_act():
    text = "TITRE: X\nSOUS-TITRE:\nCREATION:\nDEDICACE:\n\n== SCENE == [00:00:00]\n\nA: Oui. {V01}\n"
    play = parse_play(text)
    assert play.acts[0].implicit and format_play(play) == text


def test_doubt_markers_and_reformat_is_stable():
    text = ("TITRE: X\nSOUS-TITRE: pièce en trois actes\nCREATION:\nDEDICACE: À Paul\n\n== ACTE ==\n\n== SCENE ==\n\n"
            "A: Oui. {?}\nB: Non. {V02 ?}\n\n== ACTE ==\n\n== SCENE == [01:00:00]\n(( Un temps. ))\n")
    play = parse_play(text)
    a, b = play.acts[0].scenes[0].items
    assert (a.voices, a.doubtful, b.voices, b.doubtful) == ((), True, ("V02",), True)
    assert len(play.acts) == 2 and play.dedication == "À Paul"
    assert format_play(parse_play(format_play(play))) == format_play(play) == text


@pytest.mark.parametrize("bad,line", [
    ("== SCENE ==\nune ligne sans nom\n", 2), ("MARIE: hors scène\n", 1), ("== SCÈNE ==\n", 1),
    ("== SCENE == [12h31]\n", 1), ("== SCENE ==\nPRESENTS: A\nPRESENTS: B\n", 3),
    ("== SCENE ==\nTITRE: trop tard\n", 2),
    ("(( hors scène ))\n", 1), ("PRESENTS: A\n", 1)])
def test_errors_name_the_line(bad, line):
    with pytest.raises(ScriptError, match=f"ligne {line} ") as e:
        parse_play(bad)
    assert e.value.line == line


def test_build_play():
    lines = [Line(1, 2, "V01", "Un."), Line(2, 3, "V03", "Deux.", True), Line(3, 4, "V02", "Bruit."),
             Line(4, 5, "V04", "Trois."), Line(61, 62, "V01", "Quatre.")]
    scenes = [Scene(1, 0, 60), Scene(2, 60, 90), Scene(3, 90, 120)]
    play = build_play(lines, scenes, {"V01": "MARIE", "V03": "MARIE", "V02": "-", "V04": ""}, title="Épisode 1")
    s1, s2, s3 = play.acts[0].scenes
    assert s1.items == [Speech("MARIE", "Un. Deux.", voices=("V01", "V03"), doubtful=True),
                        Speech("V04", "Trois.", voices=("V04",))]
    assert s2.items == [Speech("MARIE", "Quatre.", voices=("V01",))] and (s2.start, s3.items) == (60.0, [])
    assert play.characters == [("MARIE", ""), ("V04", "")] and play.acts[0].implicit
    assert parse_play(format_play(play)) == play
    assert build_play(lines, scenes, {v: "-" for v in ("V01", "V02", "V03", "V04")}, "X").characters == []
