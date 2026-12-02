import json
import wave

from conftest import make_video

from cnews_tts.theatre.video import Track, audio_tracks, extract_audio, extract_frame, parse_tracks


def test_parse_tracks():
    js = json.dumps({"streams": [{"index": 1, "tags": {"language": "fre", "title": "Français"}},
                                 {"index": 2, "tags": {"language": "qad"}}, {"index": 3}]})
    assert parse_tracks(js) == [Track(0, "fre", "Français"), Track(1, "qad", ""), Track(2, "", "")]
    assert parse_tracks("{}") == []


def test_tracks_audio_and_frame(tmp_path):   # vidéo de 6 s, deux pistes son
    v = make_video(tmp_path, seconds=6, audio_tracks=2)
    assert len(audio_tracks(v)) == 2
    extract_audio(v, tmp_path / "a.wav", track=1, start=2.0, end=5.0)
    with wave.open(str(tmp_path / "a.wav")) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        assert abs(w.getnframes() / 16000 - 3.0) < 0.1
    extract_frame(v, 3.0, tmp_path / "f.jpg", width=320)
    assert (tmp_path / "f.jpg").stat().st_size > 0


def test_video_without_audio(tmp_path):
    assert audio_tracks(make_video(tmp_path, seconds=2, audio_tracks=0)) == []


def test_extract_audio_failure_reports_ffmpeg(tmp_path):
    import pytest

    with pytest.raises(RuntimeError, match="ffmpeg"):
        extract_audio(tmp_path / "absent.mp4", tmp_path / "a.wav")
