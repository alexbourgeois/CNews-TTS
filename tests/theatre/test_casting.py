import wave

import pytest
from conftest import sine_wav

from cnews_tts.theatre.casting import (CastingError, Sample, VoiceStat, cut_wav, load_casting, pick_samples,
                                       voice_stats, write_casting_page, write_casting_template)
from cnews_tts.theatre.model import Line

L = [Line(0, 5, "V02", "Un."), Line(5, 8, "V01", "Deux <b> & trois."), Line(8, 20, "V01", "Quatre."),
     Line(20, 21, "V01", "Cinq.", True), Line(30, 34, "V01", "Six.")]


def test_stats_and_samples():
    assert voice_stats(L) == [VoiceStat("V01", 20.0, 4), VoiceStat("V02", 5.0, 1)]
    assert [l.text for l in pick_samples(L, "V01", n=2)] == ["Quatre.", "Six."]
    assert [l.text for l in pick_samples(L, "V02", n=4)] == ["Un."]


def test_template_never_overwritten_and_load(tmp_path):
    p = tmp_path / "distribution.toml"
    assert write_casting_template(p, voice_stats(L)) is True
    text = p.read_text(encoding="utf-8")
    assert 'V01 = ""    # 20 s, 4 répliques' in text and text.startswith("# Distribution des rôles.")
    assert load_casting(p, {"V01", "V02"}) == {"V01": "", "V02": ""}
    p.write_text('[voix]\nV01 = " MARIE "\n', encoding="utf-8")
    assert write_casting_template(p, voice_stats(L)) is False
    assert load_casting(p, {"V01", "V02"}) == {"V01": "MARIE", "V02": ""}


def test_template_long_duration(tmp_path):
    p = tmp_path / "distribution.toml"
    write_casting_template(p, [VoiceStat("V01", 750.0, 214)])
    assert 'V01 = ""    # 12 min 30 s, 214 répliques' in p.read_text(encoding="utf-8")


def test_load_errors(tmp_path):
    p = tmp_path / "d.toml"
    p.write_text('[voix]\nV99 = "X"\n', encoding="utf-8")
    with pytest.raises(CastingError, match="V99"):
        load_casting(p, {"V01"})
    p.write_text('[voix]\nV01 = MARIE\n', encoding="utf-8")
    with pytest.raises(CastingError, match="guillemets"):       # message qui rappelle la forme attendue
        load_casting(p, {"V01"})
    p.write_text('[voix]\nV01 = 3\n', encoding="utf-8")
    with pytest.raises(CastingError, match="V01"):
        load_casting(p, {"V01"})


def test_cut_wav_and_page(tmp_path):
    src = sine_wav(tmp_path / "a.wav", seconds=10)
    cut_wav(src, 2.0, 99.0, tmp_path / "c.wav")
    with wave.open(str(tmp_path / "c.wav")) as f:
        assert abs(f.getnframes() / 16000 - 8.0) < 0.01
    write_casting_page(tmp_path / "d.html", voice_stats(L),
                       {"V01": [Sample(L[1], "distribution/V01-1.wav", "distribution/V01-1.jpg")]})
    html = (tmp_path / "d.html").read_text(encoding="utf-8")
    assert "Deux &lt;b&gt; &amp; trois." in html and 'src="distribution/V01-1.wav"' in html
    assert "00:00:05" in html and html.index("V01") < html.index("V02") and "celui qui écoute" in html
