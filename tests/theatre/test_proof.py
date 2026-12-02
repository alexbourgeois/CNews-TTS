from cnews_tts.theatre.playscript import Act, Direction, Play, SceneBlock, Speech
from cnews_tts.theatre.proof import layout_text, proof_html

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
        "@@SCENE@@ Scène 1", "@@NOM@@ A", "@@REP@@ Oui.", "@@SCENE@@ Scène 2", "@@NOM@@ B", "@@REP@@ Non."]


def test_proof_html():
    html = proof_html(PLAY)
    assert "&lt;b&gt;" in html and "00:12:31" in html and "V01" in html and "douteux" in html
    assert html.count("Scène 1") == 2 and "ACTE II" in html
    assert "<script" not in html and html.startswith("<!DOCTYPE html>")
