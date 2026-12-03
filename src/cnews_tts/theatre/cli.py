"""Sous-commandes « theatre prepare / script / epreuve / editer »."""

import argparse
import logging
import sys
from pathlib import Path

from cnews_tts.config import Config
from cnews_tts.theatre.model import parse_clock

log = logging.getLogger("cnews_tts.theatre")


def _clock_arg(text: str) -> float:
    try:
        return parse_clock(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from None


def add_parser(sub, common) -> None:
    p = sub.add_parser("theatre", parents=[common], help="transformer un épisode (mp4) en script de théâtre")
    tsub = p.add_subparsers(dest="theatre_command", required=True)
    pp = tsub.add_parser("prepare", help="étape 1 : transcrire, séparer les voix, découper en scènes, images")
    pp.add_argument("video", type=Path, help="fichier vidéo de l'épisode")
    pp.add_argument("--piste", type=int, help="piste son à utiliser (numéro donné quand il y en a plusieurs)")
    pp.add_argument("--debut", type=_clock_arg, help="ne traiter qu'à partir de cette heure (HH:MM:SS)")
    pp.add_argument("--fin", type=_clock_arg, help="ne traiter que jusqu'à cette heure (HH:MM:SS)")
    pp.add_argument("--voix-min", type=int, help="nombre minimal de voix à distinguer")
    pp.add_argument("--voix-max", type=int, help="nombre maximal de voix à distinguer")
    pp.add_argument("--refaire", action="store_true",
                    help="tout recalculer (distribution.toml et script.txt sont gardés)")
    ps = tsub.add_parser("script", help="appliquer la distribution des rôles et écrire script.txt")
    ps.add_argument("nom", help="nom du dossier de travail (nom de la vidéo sans extension)")
    ps.add_argument("--force", action="store_true", help="réécrire script.txt s'il existe (corrections perdues)")
    pe = tsub.add_parser("epreuve", help="vérifier script.txt, écrire l'épreuve et le texte pour la mise en page")
    pe.add_argument("nom", help="nom du dossier de travail")
    pd = tsub.add_parser("editer", help="relire et corriger script.txt dans le navigateur, la vidéo à côté")
    pd.add_argument("nom", help="nom du dossier de travail")
    pd.add_argument("--video", type=Path, help="vidéo à montrer, si elle n'est plus là où « prepare » l'a lue")
    pd.add_argument("--port", type=int, default=0, help="port du serveur local (par défaut : un port libre)")


def _out(text: str) -> None:
    """Affiche et journalise ; un caractère que la console ne sait pas écrire devient « ? »."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(text.encode(encoding, "replace").decode(encoding), flush=True)
    if text:
        log.info(text)


def _script(cfg: Config, name: str, force: bool) -> int:
    from cnews_tts.theatre.casting import CastingError, load_casting
    from cnews_tts.theatre.model import Line, Scene, load_json, write_text_atomic
    from cnews_tts.theatre.playscript import build_play, format_play
    from cnews_tts.theatre.workdir import Workdir

    w = Workdir.named(cfg.theatre_dir, name)
    if w.script.exists() and not force:
        _out(f"{w.script} existe déjà : il n'est pas réécrit, pour ne pas perdre de correction. "
             "Ajoutez --force pour le refaire depuis la distribution.")
        return 2
    if not w.lines.exists():
        _out(f"Pas de répliques dans {w.root} : lancez d'abord « theatre prepare ».")
        return 1
    if not w.casting_toml.exists():
        _out(f"{w.casting_toml} introuvable : relancez « theatre prepare » pour le recréer.")
        return 1
    lines = load_json(w.lines, Line)
    try:
        casting = load_casting(w.casting_toml, {line.voice for line in lines})
    except CastingError as e:
        _out(str(e))
        return 1
    play = build_play(lines, load_json(w.scenes, Scene), casting, title=w.root.name)
    write_text_atomic(w.script, format_play(play))
    _out(f"Écrit : {w.script}")
    unnamed = sorted(v for v, n in casting.items() if not n)
    if unnamed:
        _out(f"Voix restées sans nom (gardées sous leur numéro) : {', '.join(unnamed)}")
    _out(f"Suite : ouvrez une session Claude Code et demandez-lui de suivre {w.root / 'CONSIGNES-didascalies.md'}")
    return 0


def _proof(cfg: Config, name: str) -> int:
    from cnews_tts.theatre.model import write_text_atomic
    from cnews_tts.theatre.playscript import ScriptError, Speech, parse_play
    from cnews_tts.theatre.proof import layout_text, proof_html
    from cnews_tts.theatre.workdir import Workdir

    w = Workdir.named(cfg.theatre_dir, name)
    if not w.script.exists():
        _out(f"{w.script} introuvable : lancez d'abord « theatre script {name} ».")
        return 1
    try:
        play = parse_play(w.script.read_text(encoding="utf-8"))
    except ScriptError as e:
        _out(f"{w.script.name}, {e}")
        return 1
    write_text_atomic(w.proof_html, proof_html(play))
    write_text_atomic(w.layout_txt, layout_text(play))
    scenes = [s for act in play.acts for s in act.scenes]
    speeches = [i for s in scenes for i in s.items if isinstance(i, Speech)]
    unnamed = sorted({s.name for s in speeches if s.name[:1] == "V" and s.name[1:].isdigit()})
    acts = len([a for a in play.acts if not a.implicit])
    _out(f"{acts} acte(s), {len(scenes)} scène(s), {len(speeches)} répliques "
         f"dont {sum(s.doubtful for s in speeches)} douteuse(s) ; noms encore en numéro de voix : "
         f"{', '.join(unnamed) if unnamed else 'aucun'}.")
    _out(f"Épreuve : {w.proof_html}")
    _out(f"Texte pour la mise en page : {w.layout_txt}")
    return 0


def _edit(cfg: Config, name: str, video: Path | None, port: int) -> int:
    from cnews_tts.theatre import editor
    from cnews_tts.theatre.playscript import ScriptError
    from cnews_tts.theatre.workdir import Workdir

    w = Workdir.named(cfg.theatre_dir, name)
    if not w.script.exists():
        _out(f"{w.script} introuvable : lancez d'abord « theatre script {name} ».")
        return 1
    if video is not None and not video.is_file():
        _out(f"Vidéo introuvable : {video}")
        return 1
    try:
        session = editor.EditorSession(w, video)
    except ScriptError as e:
        _out(f"{w.script.name}, {e} (corrigez cette ligne dans un éditeur de texte, puis relancez)")
        return 1
    if session.video_path() is None:
        _out(f"Vidéo introuvable : {session.source} ; indiquez-la avec --video <fichier>.")
    try:
        return editor.run_editor(session, port=port, out=_out)
    except OSError as e:  # port déjà pris ou interdit
        _out(f"Impossible d'ouvrir l'éditeur sur le port {port} ({e.strerror or e}) : relancez sans --port.")
        return 1


def run(args, cfg: Config) -> int:
    try:
        if args.theatre_command == "prepare":
            from cnews_tts.theatre.prepare import run_prepare

            return run_prepare(cfg, args.video, track=args.piste, start=args.debut, end=args.fin,
                               min_voices=args.voix_min, max_voices=args.voix_max, redo=args.refaire, out=_out)
        if args.theatre_command == "script":
            return _script(cfg, args.nom, args.force)
        if args.theatre_command == "editer":
            return _edit(cfg, args.nom, args.video, args.port)
        return _proof(cfg, args.nom)
    except FileNotFoundError as e:
        _out(str(e))
        return 1
