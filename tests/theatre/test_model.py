import pytest

from cnews_tts.theatre.model import Word, format_clock, load_json, parse_clock, save_json


def test_clock():
    assert parse_clock("01:02:03") == 3723.0 and parse_clock("02:03") == 123.0 and parse_clock("75") == 75.0
    assert format_clock(3723.9) == "01:02:03" and format_clock(0) == "00:00:00"
    with pytest.raises(ValueError):
        parse_clock("1h02")


def test_json_roundtrip(tmp_path):
    words = [Word(0.5, 0.9, " Bonjour", True), Word(1.0, 1.2, " là.")]
    save_json(tmp_path / "mots.json", words)
    assert load_json(tmp_path / "mots.json", Word) == words
    assert not list(tmp_path.glob("*.tmp"))
