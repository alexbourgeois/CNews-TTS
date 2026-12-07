import pytest

from cnews_tts.theatre.playscript import Act, Direction, Play, SceneBlock, Speech
from cnews_tts.theatre.proof import layout_text, proof_html, scene_lines

PLAY = Play(title="Épisode 1", characters=[("MARIE", "mère de famille"), ("PAUL", "")],
            place="La scène est à la campagne.",
            acts=[Act([SceneBlock(751.0, "Marie, Paul", [Direction("La cuisine."),
                                                         Speech("MARIE", "Déjà ?", voices=("V03",)),
                                                         Speech("PAUL", "Oui @@ ⟦ <b>.", "bas", ("V01",), True)]),
                       SceneBlock(800.0)]),
                  Act([SceneBlock(900.0, "", [Speech("V07", "Bon.", voices=("V07",))])])])


def test_layout_text():
    assert layout_text(PLAY).splitlines() == [
        "@@TITRE@@ Épisode 1", "@@PERSOTITRE@@ PERSONNAGES", "@@PERSO@@ ⟦MARIE⟧, mère de famille",
        "@@PERSO@@ ⟦PAUL⟧", "@@LIEU@@ La scène est à la campagne.",
        "@@ACTE@@ ACTE PREMIER", "@@SCENE@@ Scène 1", "@@PRESENTS@@ Marie, Paul", "@@DIDA@@ La cuisine.",
        "@@NOM@@ MARIE", "@@REP@@ Déjà ?", "@@NOM@@ PAUL", "@@REP@@ ⟦(bas)⟧ Oui   <b>.",
        "@@ACTE@@ ACTE II", "@@SCENE@@ Scène 1", "@@NOM@@ V07", "@@REP@@ Bon."]


def test_layout_text_implicit_act_and_header():
    play = Play(title="X", subtitle="Pièce en un acte", dedication="À Paul",
                acts=[Act([SceneBlock(None, "", [Speech("A", "Oui.")]), SceneBlock(None, "", [Speech("B", "Non.")])],
                          implicit=True)])
    assert layout_text(play).splitlines() == [
        "@@TITRE@@ X", "@@SOUSTITRE@@ Pièce en un acte", "@@DEDICACE@@ À Paul",
        "@@SCENEP@@ Scène 1", "@@NOM@@ A", "@@REP@@ Oui.", "@@SCENE@@ Scène 2", "@@NOM@@ B", "@@REP@@ Non."]


def _long_scene():
    return SceneBlock(None, "", [Speech("A", "Un texte inventé de cent caractères environ, " + "mot " * 14)] * 30)


def _scene_tags(play):
    return [line for line in layout_text(play).splitlines() if line.startswith("@@SCENE")]


def test_layout_text_long_scene_after_scene_starts_new_page():
    play = Play(title="X", acts=[Act([SceneBlock(None, "", [Speech("A", "Oui.")]), _long_scene()], implicit=True)])
    assert _scene_tags(play) == ["@@SCENEP@@ Scène 1", "@@SCENEP@@ Scène 2"]


def test_layout_text_short_scene_after_scene_stays_on_page():
    play = Play(title="X", acts=[Act([_long_scene(), SceneBlock(None, "", [Speech("B", "Non.")])], implicit=True)])
    assert _scene_tags(play) == ["@@SCENEP@@ Scène 1", "@@SCENE@@ Scène 2"]


def test_layout_text_long_scene_after_act_title_has_no_page_break():
    play = Play(acts=[Act([_long_scene()]), Act([_long_scene()])])
    assert _scene_tags(play) == ["@@SCENE@@ Scène 1", "@@SCENE@@ Scène 1"]


def test_layout_text_first_scene_alone_without_title_page():
    play = Play(acts=[Act([_long_scene()], implicit=True)])
    assert _scene_tags(play) == ["@@SCENE@@ Scène 1"]


def test_layout_text_empty_scene_is_ignored_for_page_decision():
    play = Play(title="X", acts=[Act([SceneBlock(None, "", [Speech("A", "Oui.")]), SceneBlock(None),
                                      _long_scene()], implicit=True)])
    assert _scene_tags(play) == ["@@SCENEP@@ Scène 1", "@@SCENEP@@ Scène 2"]
    play = Play(title="X", acts=[Act([SceneBlock(None, "", [Speech("A", "Oui.")]), SceneBlock(None),
                                      SceneBlock(None, "", [Speech("B", "Non.")])], implicit=True)])
    assert _scene_tags(play) == ["@@SCENEP@@ Scène 1", "@@SCENE@@ Scène 2"]


def test_scene_lines():
    scene = SceneBlock(None, "Marie, Paul", [Direction("La cuisine."), Speech("MARIE", "Déjà ?")])
    assert scene_lines(scene) == pytest.approx((1 + 14 / 15) + (1 + 14 / 15) + (1 + 13 / 15 + 1))
    assert scene_lines(SceneBlock()) == 0


def test_proof_html():
    html = proof_html(PLAY)
    assert "&lt;b&gt;" in html and "00:12:31" in html and "V01" in html and "douteux" in html
    assert html.count("Scène 1") == 2 and "ACTE II" in html
    assert "<script" not in html and html.startswith("<!DOCTYPE html>")
