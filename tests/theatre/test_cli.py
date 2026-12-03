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


def test_cli_editer_arguments():
    import argparse
    from pathlib import Path

    from cnews_tts.theatre.cli import add_parser

    parser = argparse.ArgumentParser()
    add_parser(parser.add_subparsers(dest="command"), argparse.ArgumentParser(add_help=False))
    args = parser.parse_args(["theatre", "editer", "nom", "--video", "v.mkv", "--port", "0"])
    assert (args.theatre_command, args.nom, args.video, args.port) == ("editer", "nom", Path("v.mkv"), 0)


def test_cli_editer_runs_the_editor(config_file, prepared, monkeypatch):
    import cnews_tts.theatre.editor as editor

    seen = {}

    def fake_run_editor(session, port=0, open_browser=True, out=print):
        seen["session"], seen["port"] = session, port
        return 0

    monkeypatch.setattr(editor, "run_editor", fake_run_editor)
    assert main(["--config", str(config_file), "theatre", "script", prepared.root.name]) == 0
    assert main(["--config", str(config_file), "theatre", "editer", prepared.root.name]) == 0
    assert seen["session"].play.acts and seen["session"].workdir.root == prepared.root
    assert prepared.script_backup.exists()


def test_cli_editer_without_script(config_file, prepared, capsys):
    assert main(["--config", str(config_file), "theatre", "editer", prepared.root.name]) == 1
    assert "lancez d'abord « theatre script" in capsys.readouterr().out


def test_cli_editer_bad_script(config_file, prepared, capsys):
    prepared.script.write_text("== SCENE ==\nn'importe quoi\n", encoding="utf-8")
    assert main(["--config", str(config_file), "theatre", "editer", prepared.root.name]) == 1
    assert "script.txt, ligne 2" in capsys.readouterr().out


def test_editor_page_is_packaged():
    from importlib.resources import files

    page = (files("cnews_tts.theatre") / "editor_page.html").read_text(encoding="utf-8")
    for needle in ("/api/op", "/api/remux", "contenteditable", "caretPositionFromPoint"):
        assert needle in page


def test_cli_editer_port_taken(config_file, prepared, capsys):
    import socket

    assert main(["--config", str(config_file), "theatre", "script", prepared.root.name]) == 0
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        port = s.getsockname()[1]
        assert main(["--config", str(config_file), "theatre", "editer", prepared.root.name, "--port", str(port)]) == 1
    assert f"port {port}" in capsys.readouterr().out
