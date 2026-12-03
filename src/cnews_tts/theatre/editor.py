"""Éditeur de script.txt : serveur local qui sert la page, l'état de la pièce, les opérations et la vidéo.

Après chaque opération, script.txt est réécrit (écriture atomique) et l'état complet est renvoyé à la page, qui se
redessine : la page ne garde rien qui puisse s'écarter du fichier. Le serveur n'écoute que sur 127.0.0.1.
"""

import copy
import json
import os
import subprocess
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlparse

from cnews_tts.theatre import editing as ed
from cnews_tts.theatre.editing import EditError
from cnews_tts.theatre.model import Word, load_json, write_text_atomic
from cnews_tts.theatre.playscript import Direction, Play, ScriptError, format_play, parse_play
from cnews_tts.theatre.proof import numbered
from cnews_tts.theatre.timing import speech_times
from cnews_tts.theatre.workdir import Workdir

CHUNK = 1 << 20  # la vidéo part par blocs de 1 Mio
_TYPES = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mkv": "video/x-matroska", ".webm": "video/webm"}
_GONE = (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)  # le navigateur a coupé la connexion
# Opérations qui déplacent des éléments : après elles, les positions connues de la page ne valent plus.
_STRUCTURE = {"split", "merge", "direction_insert", "direction_delete", "scene_new", "scene_delete", "act_new",
              "act_delete"}
# Opérations qui ne changent ni le texte ni la place d'aucune réplique : les heures restent les mêmes.
_SAME_TIMES = {"speaker", "presents", "header", "characters", "direction_text"}
# Opérations sans position : elles n'ont pas besoin d'une page à jour.
_NO_POSITION = {"header", "characters"}


def _field(op: dict, key: str):
    if key not in op:
        raise EditError(f"opération incomplète : il manque « {key} »")
    return op[key]


def _ref(op: dict) -> ed.Ref:
    ref = _field(op, "ref")
    if not (isinstance(ref, list) and len(ref) == 3 and all(isinstance(k, int) for k in ref)):
        raise EditError("référence illisible : la page va se remettre à jour")
    return tuple(ref)


def _int(op: dict, key: str) -> int:
    value = _field(op, key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise EditError(f"« {key} » doit être un nombre entier")
    return value


def _str(op: dict, key: str) -> str:
    value = _field(op, key)
    if not isinstance(value, str):
        raise EditError(f"« {key} » doit être un texte")
    return value


def check_saved(play: Play) -> str:
    """Texte de script.txt, si sa relecture redonne exactement la même pièce ; sinon EditError."""
    text = format_play(play)
    try:
        same = parse_play(text) == play
    except ScriptError:
        same = False
    if not same:
        raise EditError("ce texte ne peut pas être enregistré tel quel (il serait relu autrement) : "
                        "reformulez-le, par exemple sans « : » ni « ( » en tête de ligne")
    return text


class EditorSession:
    """La pièce ouverte dans l'éditeur, son dossier de travail et sa vidéo."""

    def __init__(self, workdir: Workdir, video: Path | None):
        self.workdir = workdir
        text = workdir.script.read_text(encoding="utf-8")
        self.play = parse_play(format_play(parse_play(text)))  # ScriptError remonte telle quelle
        self.words = load_json(workdir.words, Word) if workdir.words.exists() else []
        params = json.loads(workdir.params.read_text(encoding="utf-8")) if workdir.params.exists() else {}
        self.source = Path(video) if video else (Path(params["video"]) if params.get("video") else None)
        self.track = int(params.get("track") or 0)
        write_text_atomic(workdir.script_backup, text)  # état d'avant cette séance d'édition
        self.times = speech_times(self.play, self.words)
        self.revision = 0  # augmente à chaque opération qui déplace des éléments
        self._lock = threading.Lock()
        self._remux_lock = threading.Lock()

    def video_path(self) -> Path | None:
        """La copie MP4 si elle existe, sinon la vidéo d'origine si elle existe, sinon None."""
        if self.workdir.video_copy.exists():
            return self.workdir.video_copy
        return self.source if self.source and self.source.is_file() else None

    def state(self) -> dict:
        with self._lock:
            return self._state()

    def _state(self) -> dict:
        play, times = self.play, self.times
        path = self.video_path()
        is_copy = path is not None and path == self.workdir.video_copy
        acts = []
        for a, (title, scenes) in enumerate(numbered(play)):
            out_scenes = []
            for s, (number, scene) in enumerate(scenes):
                present, others = ed.menu_names(play, a, s)
                items = []
                for i, item in enumerate(scene.items):
                    if isinstance(item, Direction):
                        items.append({"kind": "direction", "text": item.text})
                    else:
                        items.append({"kind": "speech", "name": item.name, "cue": item.cue, "text": item.text,
                                      "doubtful": item.doubtful, "time": times.get((a, s, i), 0.0),
                                      "can_merge": ed.can_merge(play, (a, s, i))})
                out_scenes.append({"number": number, "start": scene.start, "present": scene.present,
                                   "menu": {"present": present, "others": others}, "items": items})
            acts.append({"title": title, "scenes": out_scenes})
        return {"name": self.workdir.root.name, "revision": self.revision, "title": play.title,
                "subtitle": play.subtitle, "creation": play.creation, "dedication": play.dedication,
                "place": play.place,
                "characters": [[n, about] for n, about in play.characters],
                "video": {"url": None if path is None else ("/video?copie" if is_copy else "/video"),
                          "path": str(self.source) if self.source else "", "copy": is_copy},
                "acts": acts}

    def _first_time(self, play: Play, times: dict, act: int, scene: int) -> float | None:
        refs = [r for r in times if r[:2] == (act, scene)]
        return float(int(times[min(refs)])) if refs else None

    def _run(self, play: Play, op: dict) -> None:
        kind = _field(op, "op")
        if kind == "text":
            ed.set_text(play, _ref(op), _str(op, "text"))
        elif kind == "speaker":
            ed.set_speaker(play, _ref(op), _str(op, "name"))
        elif kind == "split":
            ed.split_speech(play, _ref(op), _int(op, "offset"), _str(op, "name"))
        elif kind == "merge":
            ed.merge_with_previous(play, _ref(op))
        elif kind == "direction_insert":
            ed.insert_direction(play, _ref(op), _int(op, "offset"), _str(op, "text"))
        elif kind == "direction_text":
            ed.set_direction(play, _ref(op), _str(op, "text"))
        elif kind == "direction_delete":
            ed.delete_direction(play, _ref(op))
        elif kind == "scene_new":
            a, s = ed.new_scene(play, _ref(op), _int(op, "offset"), None)
            play.acts[a].scenes[s].start = self._first_time(play, speech_times(play, self.words), a, s)
        elif kind == "scene_delete":
            ed.delete_scene(play, _int(op, "act"), _int(op, "scene"))
        elif kind == "presents":
            ed.set_presents(play, _int(op, "act"), _int(op, "scene"), _str(op, "text"))
        elif kind == "act_new":
            a = ed.new_act(play, _ref(op), _int(op, "offset"), None)
            if play.acts[a].scenes[0].start is None:
                play.acts[a].scenes[0].start = self._first_time(play, speech_times(play, self.words), a, 0)
        elif kind == "act_delete":
            ed.delete_act(play, _int(op, "act"))
        elif kind == "header":
            ed.set_header(play, _str(op, "field"), _str(op, "text"))
        elif kind == "characters":
            ed.set_characters(play, _str(op, "text"))
        else:
            raise EditError(f"opération inconnue : {kind!r}")

    def apply(self, op: dict) -> dict:
        """Applique une opération sur une copie de la pièce ; enregistre si tout va bien. EditError sinon."""
        if not isinstance(op, dict):
            raise EditError("opération illisible")
        with self._lock:
            kind = op.get("op")
            if kind not in _NO_POSITION and op.get("revision") != self.revision:
                raise EditError("la page n'était plus à jour : elle se remet à jour, recommencez")
            play = copy.deepcopy(self.play)
            self._run(play, op)
            text = check_saved(play)
            write_text_atomic(self.workdir.script, text)
            times = self.times if kind in _SAME_TIMES else speech_times(play, self.words)
            self.play, self.times = play, times
            if kind in _STRUCTURE:
                self.revision += 1
            return self._state()

    def remux(self) -> None:
        """Copie de la vidéo en MP4, sans réencodage (image et piste son de prepare) ; RuntimeError si ffmpeg échoue."""
        with self._remux_lock:
            if self.workdir.video_copy.exists():
                return
            if not (self.source and self.source.is_file()):
                raise RuntimeError(f"vidéo introuvable : {self.source}")
            tmp = self.workdir.root / "video.tmp.mp4"
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(self.source), "-map", "0:v:0", "-map",
                   f"0:a:{self.track}", "-c", "copy", "-movflags", "+faststart", str(tmp)]
            result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if result.returncode != 0:
                tmp.unlink(missing_ok=True)
                raise RuntimeError("la copie en MP4 a échoué : " + (result.stderr.strip()[-300:] or "ffmpeg"))
            os.replace(tmp, self.workdir.video_copy)


def _page() -> bytes:
    return (files("cnews_tts.theatre") / "editor_page.html").read_bytes()


def start_editor(session: EditorSession, port: int = 0) -> ThreadingHTTPServer:
    """Serveur de l'éditeur en tâche de fond, sur 127.0.0.1 ; port 0 : le système en choisit un libre."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # pas une ligne par requête dans la console
            pass

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/":
                self._send(200, _page(), "text/html; charset=utf-8")
            elif path == "/api/piece":
                self._json(session.state())
            elif path == "/video":
                self._video()
            else:
                self._send(404, b"", "text/plain")

        def _foreign(self) -> bool:
            """Requête venue d'un autre site ouvert dans le navigateur (seule la page de l'éditeur peut écrire)."""
            port = self.server.server_address[1]
            ours = {f"127.0.0.1:{port}", f"localhost:{port}"}
            origin = self.headers.get("Origin")
            if origin is not None and urlparse(origin).netloc not in ours:
                return True
            return self.headers.get("Host", "") not in ours

        def do_POST(self):
            path = urlparse(self.path).path
            if self._foreign():
                self._json({"error": "requête refusée : elle ne vient pas de la page de l'éditeur"}, 403)
                return
            try:
                if not self.headers.get("Content-Type", "").startswith("application/json"):
                    raise EditError("requête illisible (JSON attendu)")
                body = self.rfile.read(int(self.headers.get("Content-Length", 0) or 0))
                if path == "/api/op":
                    try:
                        op = json.loads(body or b"{}")
                    except ValueError:
                        raise EditError("opération illisible") from None
                    self._json(session.apply(op))
                elif path == "/api/remux":
                    session.remux()
                    self._json(session.state())
                else:
                    self._send(404, b"", "text/plain")
            except EditError as e:
                self._json({"error": str(e)}, 400)
            except _GONE:
                pass
            except Exception as e:  # jamais de trace Python dans la page
                self._json({"error": str(e) or type(e).__name__}, 500)

        def _json(self, obj, status: int = 200):
            self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _send(self, status: int, body: bytes, content_type: str, headers: dict | None = None):
            try:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                for key, value in (headers or {}).items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)
            except _GONE:
                pass

        def _video(self):
            video = session.video_path()
            if video is None:
                self._send(404, b"", "text/plain")
                return
            size = video.stat().st_size
            first, last, status = 0, size - 1, 200
            spec = self.headers.get("Range", "")
            if spec.startswith("bytes=") and "," not in spec:
                start, _, end = spec[6:].strip().partition("-")
                try:
                    if start:
                        first, last = int(start), min(int(end), size - 1) if end else size - 1
                    elif end:
                        first = max(size - int(end), 0)
                except ValueError:
                    first, last = size, size - 1
                if first >= size or first > last:
                    self._send(416, b"", "text/plain", {"Content-Range": f"bytes */{size}"})
                    return
                status = 206
            try:
                self.send_response(status)
                self.send_header("Content-Type", _TYPES.get(video.suffix.lower(), "application/octet-stream"))
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(last - first + 1))
                if status == 206:
                    self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
                self.end_headers()
                with open(video, "rb") as f:
                    f.seek(first)
                    left = last - first + 1
                    while left > 0:
                        block = f.read(min(CHUNK, left))
                        if not block:
                            break
                        self.wfile.write(block)
                        left -= len(block)
            except _GONE:
                pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def run_editor(session: EditorSession, port: int = 0, open_browser: bool = True, out=print) -> int:
    """Lance l'éditeur, ouvre le navigateur et sert jusqu'à Ctrl + C."""
    server = start_editor(session, port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    out(f"Éditeur ouvert : {url}")
    out(f"Chaque correction est enregistrée dans {session.workdir.script} "
        f"(copie d'avant cette séance : {session.workdir.script_backup.name}).")
    out("Pour arrêter l'éditeur : Ctrl + C dans cette fenêtre.")
    if open_browser:
        webbrowser.open(url)
    stop = threading.Event()
    try:
        while not stop.wait(0.5):
            pass
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
    out(f"Éditeur arrêté. Pour refaire l'épreuve : theatre epreuve {session.workdir.root.name}")
    return 0
