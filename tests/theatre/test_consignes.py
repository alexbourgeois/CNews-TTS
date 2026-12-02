from importlib.resources import files


def test_consignes_are_packaged_and_complete():
    folder = files("cnews_tts.theatre") / "consignes"
    text = (folder / "didascalies.md").read_text(encoding="utf-8")
    for needed in ("== ACTE ==", "== SCENE ==", "PRESENTS:", "((", "{V03}", "scenes.json", "avancement-didascalies.md",
                   "doutes.md", "theatre epreuve", "3 à 5 actes", "ponctuation", "caméra"):
        assert needed in text, needed
    maquette = (folder / "maquette.html").read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in maquette and "onclick" not in maquette and "data-choice" not in maquette
    assert (folder / "mise-en-page.md").is_file()
