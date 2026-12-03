from pathlib import Path

import pytest

from cnews_tts.theatre.workdir import Workdir


def test_workdir(tmp_path):
    w = Workdir.for_video(tmp_path, Path("D:/videos/Épisode 1.mp4"))
    assert w.root == tmp_path / "Épisode 1" and w.script.name == "script.txt"
    assert w.scene_dir(12) == w.root / "scenes" / "S012"
    w.root.mkdir(parents=True)
    with pytest.raises(FileNotFoundError, match="Épisode 1"):   # le message liste les dossiers existants
        Workdir.named(tmp_path, "episode2")
    assert Workdir.named(tmp_path, "Épisode 1").root == w.root


def test_workdir_file_names(tmp_path):
    w = Workdir(tmp_path)
    names = [p.name for p in (w.audio, w.params, w.words, w.turns, w.cuts, w.scenes, w.lines, w.scenes_dir,
                              w.casting_dir, w.casting_html, w.casting_toml, w.script, w.proof_html, w.layout_txt)]
    assert names == ["audio.wav", "prepare.json", "mots.json", "tours.json", "coupes.json", "scenes.json",
                     "repliques.json", "scenes", "distribution", "distribution.html", "distribution.toml",
                     "script.txt", "epreuve.html", "mise-en-page.txt"]


def test_workdir_editor_files(tmp_path):
    w = Workdir(tmp_path)
    assert (w.script_backup.name, w.video_copy.name) == ("script.txt.avant-edition", "video.mp4")
