import pytest

from cnews_tts.theatre.model import Turn
from cnews_tts.theatre.voices import diarize, number_voices


def test_number_voices():
    raw = [(0.0, 2.0, "SPEAKER_01"), (2.0, 9.0, "SPEAKER_00"), (9.0, 10.0, "SPEAKER_01"), (10.0, 13.0, "SPEAKER_02")]
    assert number_voices(raw, offset=100.0) == [Turn(100.0, 102.0, "V02"), Turn(102.0, 109.0, "V01"),
                                                Turn(109.0, 110.0, "V02"), Turn(110.0, 113.0, "V03")]
    assert number_voices([]) == []


def test_diarize_without_token(tmp_path):
    with pytest.raises(RuntimeError, match="HF_TOKEN"):
        diarize(tmp_path / "a.wav", token="")
