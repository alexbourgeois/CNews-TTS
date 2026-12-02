import pytest

from cnews_tts.__main__ import main


def test_cli_script_and_epreuve(config_file, prepared, capsys):   # dossier préparé, distribution remplie
    assert main(["--config", str(config_file), "theatre", "script", prepared.root.name]) == 0
    assert main(["--config", str(config_file), "theatre", "script", prepared.root.name]) == 2      # refuse d'écraser
    assert main(["--config", str(config_file), "theatre", "script", prepared.root.name, "--force"]) == 0
    assert "MARIE:" in prepared.script.read_text(encoding="utf-8")
    assert main(["--config", str(config_file), "theatre", "epreuve", prepared.root.name]) == 0
    assert prepared.proof_html.exists() and prepared.layout_txt.read_text(encoding="utf-8").startswith("@@TITRE@@ ")
    prepared.script.write_text("== SCENE ==\nn'importe quoi\n", encoding="utf-8")
    assert main(["--config", str(config_file), "theatre", "epreuve", prepared.root.name]) == 1
    assert "ligne 2" in capsys.readouterr().out


def test_cli_bad_casting(config_file, prepared):
    prepared.casting_toml.write_text("[voix]\nV01 = MARIE\n", encoding="utf-8")
    assert main(["--config", str(config_file), "theatre", "script", prepared.root.name]) == 1
    assert not prepared.script.exists()


def test_cli_times_and_unknown_name(config_file, capsys):
    with pytest.raises(SystemExit):
        main(["--config", str(config_file), "theatre", "prepare", "x.mp4", "--debut", "1h02"])
    assert main(["--config", str(config_file), "theatre", "script", "inconnu"]) == 1


def test_output_survives_a_windows_console(monkeypatch):
    import io

    from cnews_tts.theatre import cli

    raw = io.BytesIO()
    monkeypatch.setattr("sys.stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    cli._out("Traité : 00:00:00 → 00:00:30 ⟦V01⟧")
    import sys
    sys.stdout.flush()
    assert raw.getvalue().decode("cp1252").startswith("Traité : 00:00:00 ? 00:00:30")
