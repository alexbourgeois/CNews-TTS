import json
import socket
import urllib.error
import urllib.request

import pytest

from cnews_tts.theatre.editing import EditError
from cnews_tts.theatre.editor import EditorSession, start_editor
from cnews_tts.theatre.model import Word, save_json
from cnews_tts.theatre.workdir import Workdir
from conftest import make_video
from test_editing import SCRIPT

WORDS = [Word(10.0 + 0.5 * k, 10.4 + 0.5 * k, " " + t) for k, t in enumerate(
    "Tu viens ? Non. Oui. Bon. Encore.".split())]


@pytest.fixture
def workdir(tmp_path):
    w = Workdir(tmp_path / "essai")
    w.root.mkdir()
    w.script.write_text(SCRIPT, encoding="utf-8")
    save_json(w.words, WORDS)
    video = make_video(tmp_path, seconds=3)
    w.params.write_text(json.dumps({"video": str(video), "track": 0}), encoding="utf-8")
    return w


@pytest.fixture
def server(workdir):
    srv = start_editor(EditorSession(workdir, None), port=0)
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def get(url, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {})) as r:
        return r.status, dict(r.headers), r.read()


def post(url, data, headers=None):
    headers = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(url, json.dumps(data).encode(), headers, method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_page_and_state(server):
    _, _, page = get(server + "/")
    assert b'id="texte"' in page and b'id="video"' in page
    _, _, body = get(server + "/api/piece")
    state = json.loads(body)
    scene = state["acts"][0]["scenes"][0]
    assert scene["menu"]["present"] == ["MARIE", "LA MÈRE DE LÉA", "LE FACTEUR"]
    speeches = [i for i in scene["items"] if i["kind"] == "speech"]
    assert speeches and all(isinstance(i["time"], float) for i in speeches)
    assert speeches[0]["time"] == 10.0 and speeches[0]["can_merge"] is False and speeches[1]["can_merge"] is True
    assert state["name"] == "essai" and state["place"] == "Une maison." and scene["number"] == 1


def test_op_saves_script_and_backup(server, workdir):
    status, state = post(server + "/api/op", {"op": "speaker", "ref": [0, 0, 2], "name": "LÉA",
                                                "revision": 0})
    assert status == 200 and state["acts"][0]["scenes"][0]["items"][2]["name"] == "LÉA"
    assert "LÉA: Oui. {V02 ?}" in workdir.script.read_text(encoding="utf-8")
    assert "PAUL: Oui. {V02 ?}" in workdir.script_backup.read_text(encoding="utf-8")


def test_bad_operation_answers_400_and_keeps_file(server, workdir):     # point de vigilance 2
    before = workdir.script.read_bytes()
    for op in ({"op": "merge", "ref": [0, 0, 1], "revision": 0}, {"op": "nope"},
               {"op": "text", "ref": [9, 9, 9], "text": "x", "revision": 0},
               {"op": "text", "ref": [0, 0, 2], "revision": 0},
               {"op": "characters", "text": "LIEU: Paris"},
               {"op": "text", "ref": [0, 0, 2], "text": "x"}):                      # le dernier : sans révision
        status, body = post(server + "/api/op", op)
        assert status == 400 and body["error"], op
    assert workdir.script.read_bytes() == before


def test_scene_new_takes_the_time_of_its_first_speech(workdir):
    session = EditorSession(workdir, None)
    state = session.apply({"op": "scene_new", "ref": [0, 0, 3], "offset": 0, "revision": 0})
    assert state["acts"][0]["scenes"][1]["start"] == 12.0                   # « Bon. » à 12,5 s, arrondi
    assert "== SCENE == [00:00:12]" in workdir.script.read_text(encoding="utf-8")


def test_video_ranges(server, workdir):                                   # point de vigilance 3
    size = (workdir.root.parent / "episode.mp4").stat().st_size
    status, headers, body = get(server + "/video", {"Range": "bytes=0-99"})
    assert status == 206 and len(body) == 100 and headers["Content-Range"] == f"bytes 0-99/{size}"
    assert headers["Content-Type"] == "video/mp4" and headers["Accept-Ranges"] == "bytes"
    status, _, body = get(server + "/video", {"Range": "bytes=100-"})
    assert status == 206 and len(body) == size - 100
    with pytest.raises(urllib.error.HTTPError) as e:
        get(server + "/video", {"Range": f"bytes={size}-"})
    assert e.value.code == 416
    status, _, body = get(server + "/video")
    assert status == 200 and len(body) == size


def test_client_disconnect_does_not_kill_server(server):                  # point de vigilance 3
    port = int(server.rsplit(":", 1)[1])
    with socket.create_connection(("127.0.0.1", port)) as s:
        s.sendall(b"GET /video HTTP/1.1\r\nHost: x\r\n\r\n")
        s.recv(10)
    status, _, _ = get(server + "/api/piece")
    assert status == 200


def test_state_without_video(workdir, tmp_path):                           # point de vigilance 4
    missing = tmp_path / "ailleurs.mkv"
    workdir.params.write_text(json.dumps({"video": str(missing), "track": 0}), encoding="utf-8")
    session = EditorSession(workdir, None)
    assert session.state()["video"]["url"] is None and session.state()["video"]["path"] == str(missing)
    srv = start_editor(session, port=0)
    try:
        with pytest.raises(urllib.error.HTTPError) as e:
            get(f"http://127.0.0.1:{srv.server_address[1]}/video")
        assert e.value.code == 404
    finally:
        srv.shutdown()
        srv.server_close()


def test_remux_copies_to_mp4(workdir):
    session = EditorSession(workdir, None)
    assert session.state()["video"]["copy"] is False
    session.remux()
    assert workdir.video_copy.exists() and session.video_path() == workdir.video_copy
    assert session.state()["video"]["copy"] is True


def test_remux_failure_is_a_clear_error(workdir, tmp_path):
    bad = tmp_path / "abime.mkv"
    bad.write_bytes(b"pas une video")
    session = EditorSession(workdir, bad)
    with pytest.raises(RuntimeError):
        session.remux()
    assert not workdir.video_copy.exists()


def test_stale_page_is_refused(workdir):                     # références d'avant une coupe, une fusion…
    session = EditorSession(workdir, None)
    assert session.apply({"op": "merge", "ref": [0, 0, 3], "revision": 0})["revision"] == 1
    before = workdir.script.read_bytes()
    with pytest.raises(EditError, match="à jour"):
        session.apply({"op": "text", "ref": [0, 0, 4], "text": "Écrasé.", "revision": 0})
    assert workdir.script.read_bytes() == before
    state = session.apply({"op": "text", "ref": [0, 0, 4], "text": "Encore !", "revision": 1})
    assert state["revision"] == 1                                # une frappe ne change pas les positions
    assert session.apply({"op": "header", "field": "title", "text": "T"})["title"] == "T"   # pas de position


def test_times_kept_when_no_speech_changes(workdir, monkeypatch):
    import cnews_tts.theatre.editor as editor

    session = EditorSession(workdir, None)
    calls = []
    monkeypatch.setattr(editor, "speech_times", lambda p, w: calls.append(1) or {})
    session.apply({"op": "speaker", "ref": [0, 0, 2], "name": "LÉA", "revision": 0})
    session.apply({"op": "presents", "act": 0, "scene": 0, "text": "Marie", "revision": 0})
    session.apply({"op": "header", "field": "title", "text": "T"})
    assert calls == []
    session.apply({"op": "text", "ref": [0, 0, 2], "text": "Si.", "revision": 0})
    assert calls == [1]


def test_other_sites_cannot_write(server, workdir):          # une page web ouverte ailleurs dans le navigateur
    before = workdir.script.read_bytes()
    op = {"op": "header", "field": "title", "text": "Piraté"}
    status, _ = post(server + "/api/op", op, {"Content-Type": "text/plain"})
    assert status == 400
    status, _ = post(server + "/api/op", op, {"Origin": "https://exemple.com"})
    assert status == 403
    assert workdir.script.read_bytes() == before
    assert post(server + "/api/op", op, {"Origin": server})[0] == 200
