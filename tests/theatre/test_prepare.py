from conftest import SEGS, FakeDiarizer, FakeModel, make_video

from cnews_tts.theatre.model import Word, load_json
from cnews_tts.theatre.prepare import run_prepare
from cnews_tts.theatre.workdir import Workdir


def test_prepare_end_to_end_then_cached(cfg, tmp_path):
    video = make_video(tmp_path, seconds=30, audio_tracks=1)
    model, diar = FakeModel(SEGS), FakeDiarizer([(0.0, 15.0, "A"), (15.0, 30.0, "B")])
    said = []
    assert run_prepare(cfg, video, model=model, diarizer=diar, out=said.append) == 0
    w = Workdir.for_video(cfg.theatre_dir, video)
    for p in (w.audio, w.words, w.turns, w.scenes, w.lines, w.casting_html, w.casting_toml,
              w.scene_dir(1) / "planche.jpg", w.root / "CONSIGNES-didascalies.md", w.root / "maquette.html"):
        assert p.exists(), p
    assert any("distribution.html" in s and "theatre script" in s for s in said)
    w.casting_toml.write_text('[voix]\nV01 = "MARIE"\n', encoding="utf-8")
    assert run_prepare(cfg, video, model=model, diarizer=diar, out=lambda s: None) == 0
    assert (len(model.calls), len(diar.calls)) == (1, 1)                 # rien recalculé
    assert "MARIE" in w.casting_toml.read_text(encoding="utf-8")         # jamais écrasé


def test_prepare_asks_for_the_track(cfg, tmp_path):
    said, video = [], make_video(tmp_path, seconds=4, audio_tracks=2)
    assert run_prepare(cfg, video, model=FakeModel([]), out=said.append) == 2
    assert any("--piste" in s for s in said) and not Workdir.for_video(cfg.theatre_dir, video).audio.exists()


def test_prepare_without_sound(cfg, tmp_path):
    said = []
    assert run_prepare(cfg, make_video(tmp_path, seconds=2, audio_tracks=0), out=said.append) == 1
    assert any("son" in s for s in said)


def test_prepare_missing_token_keeps_the_words(cfg, tmp_path):
    def no_token(*a, **k):
        raise RuntimeError("Jeton Hugging Face manquant")
    video, model, said = make_video(tmp_path, seconds=30, audio_tracks=1), FakeModel(SEGS), []
    assert run_prepare(cfg, video, model=model, diarizer=no_token, out=said.append) == 2
    assert any("Jeton" in s for s in said)
    assert run_prepare(cfg, video, model=model, diarizer=FakeDiarizer([(0.0, 30.0, "A")]), out=lambda s: None) == 0
    assert len(model.calls) == 1


def test_prepare_refuses_changed_range_without_redo(cfg, tmp_path):
    video = make_video(tmp_path, seconds=30, audio_tracks=1)
    args = dict(model=FakeModel(SEGS), diarizer=FakeDiarizer([(0.0, 30.0, "A")]), out=lambda s: None)
    assert run_prepare(cfg, video, **args) == 0
    said = []
    assert run_prepare(cfg, video, start=10.0, **{**args, "out": said.append}) == 2
    assert any("--refaire" in s for s in said)
    w = Workdir.for_video(cfg.theatre_dir, video)
    w.script.write_text("à garder", encoding="utf-8")
    assert run_prepare(cfg, video, start=10.0, redo=True, **args) == 0
    assert w.script.read_text(encoding="utf-8") == "à garder"
    assert all(word.start >= 10.0 for word in load_json(w.words, Word))


def test_prepare_refuses_another_video_with_the_same_name(cfg, tmp_path):   # même dossier de travail
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    first, other = make_video(tmp_path / "a", seconds=30), make_video(tmp_path / "b", seconds=20)
    args = dict(model=FakeModel(SEGS), diarizer=FakeDiarizer([(0.0, 30.0, "A")]))
    assert run_prepare(cfg, first, out=lambda s: None, **args) == 0
    said = []
    assert run_prepare(cfg, other, out=said.append, **args) == 2
    assert any("autre vidéo" in s for s in said) and any("--refaire" in s for s in said)
    moved = tmp_path / "ailleurs"
    moved.mkdir()
    assert run_prepare(cfg, first.rename(moved / first.name), out=lambda s: None, **args) == 0   # déplacée


def test_prepare_passes_voice_bounds(cfg, tmp_path):
    video = make_video(tmp_path, seconds=30, audio_tracks=1)
    diar = FakeDiarizer([(0.0, 30.0, "A")])
    assert run_prepare(cfg, video, min_voices=2, max_voices=5, model=FakeModel(SEGS), diarizer=diar,
                       out=lambda s: None) == 0
    assert diar.calls[0]["min_speakers"] == 2 and diar.calls[0]["max_speakers"] == 5


def test_prepare_without_any_word_and_without_video(cfg, tmp_path):
    video = make_video(tmp_path, seconds=10, audio_tracks=1)
    said = []
    assert run_prepare(cfg, video, model=FakeModel([]), diarizer=FakeDiarizer([]), out=said.append) == 0
    assert any("Aucun mot" in s for s in said)
    assert run_prepare(cfg, tmp_path / "absent.mp4", out=lambda s: None) == 1


def test_prepare_uses_the_cut_threshold_setting(cfg, tmp_path, monkeypatch):
    import dataclasses

    from cnews_tts.theatre import prepare

    seen = []
    monkeypatch.setattr(prepare, "detect_cuts", lambda video, start, end, threshold: seen.append(threshold) or [])
    cfg = dataclasses.replace(cfg, theatre=dataclasses.replace(cfg.theatre, cut_threshold=0.22))
    video = make_video(tmp_path, seconds=30, audio_tracks=1)
    assert run_prepare(cfg, video, model=FakeModel(SEGS), diarizer=FakeDiarizer([(0.0, 30.0, "A")]),
                       out=lambda s: None) == 0
    assert seen == [0.22]
