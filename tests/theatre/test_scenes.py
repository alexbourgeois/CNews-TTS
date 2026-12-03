from conftest import solid_jpg, two_color_video
from PIL import Image

from cnews_tts.theatre.model import Scene, Word
from cnews_tts.theatre.scenes import (detect_cuts, make_sheet, parse_showinfo, provisional_scenes, render_scene,
                                      sheet_times)


def test_parse_showinfo():
    err = ("[Parsed_showinfo_2 @ 0x1] n:   0 pts:  90 pts_time:12.48 duration...\nbruit\n"
           "[Parsed_showinfo_2 @ 0x1] n:1 pts_time:31.2 x")
    assert parse_showinfo(err) == [12.48, 31.2]


def words_at(*spans):   # (début, fin) de blocs de parole continus, un mot par seconde
    return [Word(float(t), t + 0.9, " mot") for a, b in spans for t in range(a, b)]


def test_provisional_scenes():
    words = words_at((0, 40), (50, 100), (103, 160))          # silences : 40–50, 100–103 (trop court)
    cuts = [10.0, 44.0, 47.0, 101.0, 130.0]                   # 44 et 47 dans le silence ; milieu = 45
    assert provisional_scenes(cuts, words, 0.0, 170.0) == [Scene(1, 0.0, 44.0), Scene(2, 44.0, 170.0)]


def test_short_scenes_and_no_words():
    words = words_at((0, 10), (15, 20), (26, 90))             # frontières candidates à 12 et 23
    assert provisional_scenes([12.0, 23.0], words, 0.0, 90.0) == [Scene(1, 0.0, 23.0), Scene(2, 23.0, 90.0)]
    assert provisional_scenes([5.0], [], 0.0, 60.0) == [Scene(1, 0.0, 60.0)]


def test_short_last_scene_is_merged():
    words = words_at((0, 40), (50, 80))                       # silence final 80–90 : coupe à 87, scène de 3 s
    assert provisional_scenes([45.0, 87.0], words, 0.0, 90.0) == [Scene(1, 0.0, 45.0), Scene(2, 45.0, 90.0)]


def test_sheet_times_and_sheet(tmp_path):
    assert sheet_times(Scene(1, 100.0, 160.0), n=6) == [105.0, 115.0, 125.0, 135.0, 145.0, 155.0]
    frames = [(solid_jpg(tmp_path, i, size=(960, 540)), f"00:00:0{i}") for i in range(5)]
    make_sheet(frames, tmp_path / "planche.jpg")
    assert Image.open(tmp_path / "planche.jpg").size == (1440, 540)   # 3 colonnes de 480×270, 2 rangées


def test_detect_cuts_and_render_scene(tmp_path):              # 3 s d'une couleur puis 3 s d'une autre
    video = two_color_video(tmp_path)
    cuts = detect_cuts(video, None, None)
    assert len(cuts) == 1 and abs(cuts[0] - 3.0) < 0.2
    late = detect_cuts(video, 1.0, 6.0)                       # heures comptées depuis le début du fichier
    assert len(late) == 1 and abs(late[0] - 3.0) < 0.2
    render_scene(video, Scene(1, 0.0, 6.0), tmp_path / "S001", n=3)
    assert sorted(p.name for p in (tmp_path / "S001").iterdir()) == [
        "00-00-01.jpg", "00-00-03.jpg", "00-00-05.jpg", "planche.jpg"]


def test_cover_picture_is_not_taken_for_the_video(tmp_path):     # mkv / mp4 avec jaquette plus grande que l'image
    from conftest import with_big_cover

    video = with_big_cover(two_color_video(tmp_path))
    cuts = detect_cuts(video, None, None)
    assert len(cuts) == 1 and abs(cuts[0] - 3.0) < 0.2
    render_scene(video, Scene(1, 0.0, 2.0), tmp_path / "S001", n=1)
    r, g, b = Image.open(tmp_path / "S001" / "00-00-01.jpg").convert("RGB").getpixel((10, 10))
    assert r > 200 and b < 60                                     # rouge de la vidéo, pas le bleu de la jaquette
