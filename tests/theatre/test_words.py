from pathlib import Path

from conftest import FakeModel, seg

from cnews_tts.theatre.words import transcribe_words


def test_words_offset_doubt_and_blacklist(cfg):
    segs = [seg(" Bonjour à tous.", [(0.0, 0.4, " Bonjour"), (0.4, 0.5, " à"), (0.5, 0.9, " tous.")]),
            seg(" Sous-titrage ST' 501", [(5.0, 6.0, " Sous-titrage")]),
            seg(" Euh oui.", [(9.0, 9.2, " Euh"), (9.2, 9.5, " oui.")], avg_logprob=-1.4)]
    model = FakeModel(segs)
    seen = []
    words, dropped = transcribe_words(model, Path("a.wav"), cfg, offset=600.0, progress=seen.append)
    assert dropped == 1
    assert [(w.start, w.text, w.doubtful) for w in words] == [
        (600.0, " Bonjour", False), (600.4, " à", False), (600.5, " tous.", False),
        (609.0, " Euh", True), (609.2, " oui.", True)]
    assert seen == [0.9, 6.0, 9.5]
    kw = model.calls[0]
    assert kw["word_timestamps"] is True and kw["vad_filter"] is True and kw["language"] == "fr"
    assert kw["condition_on_previous_text"] is False


def test_doubt_thresholds(cfg):   # un seul critère suffit
    for extra in ({"compression_ratio": 2.5}, {"no_speech_prob": 0.7}):
        words, _ = transcribe_words(FakeModel([seg(" Oui.", [(0, 1, " Oui.")], **extra)]), Path("a.wav"), cfg)
        assert words[0].doubtful
