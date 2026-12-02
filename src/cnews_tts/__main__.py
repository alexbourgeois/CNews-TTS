"""Ligne de commande : python -m cnews_tts [--config config.toml] <commande>."""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from cnews_tts.config import load_config
from cnews_tts.coverage import coverage_report
from cnews_tts.theatre import cli as theatre_cli

log = logging.getLogger("cnews_tts")


def _setup_logging(log_file: Path, console: bool = True) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    log.setLevel(logging.INFO)
    handlers = [logging.FileHandler(log_file, encoding="utf-8")]
    if console:
        handlers.append(logging.StreamHandler())
    for handler in handlers:
        handler.setFormatter(fmt)
        log.addHandler(handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cnews_tts", description="Capture et transcription d'un direct TV.")
    parser.add_argument("--config", type=Path, default=Path("config.toml"), help="fichier de réglages")
    source_help = "direct à utiliser : nom d'une section [sources.<nom>] de config.toml (ex. cnews, france4)"
    parser.add_argument("--source", help=source_help)
    common = argparse.ArgumentParser(add_help=False)  # --source accepté aussi après la commande
    common.add_argument("--source", default=argparse.SUPPRESS, help=source_help)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("capture", parents=[common], help="enregistrer le direct en continu (Ctrl+C pour arrêter)")
    p_tr = sub.add_parser("transcribe", parents=[common], help="transcrire les fichiers audio en attente, puis s'arrêter")
    p_tr.add_argument("--watch", action="store_true",
                      help="rester ouvert et transcrire chaque fichier dès qu'il est terminé (Ctrl+C pour arrêter)")

    p_follow = sub.add_parser("follow", parents=[common], help="afficher le texte au fur et à mesure (Ctrl+C pour arrêter)")
    p_follow.add_argument("--lines", type=int, default=10, help="nombre de phrases déjà transcrites à afficher")
    p_follow.add_argument("--alert", action="store_true",
                          help="jouer un son quand un mot de la liste [alert] de config.toml est prononcé")

    p_live = sub.add_parser("live", parents=[common], help="transcrire le direct avec quelques secondes de retard (Ctrl+C pour arrêter)")
    p_live.add_argument("--speak", action="store_true", help="lire le texte à voix haute (voix française Piper)")
    p_live.add_argument("--condense", action="store_true",
                        help="n'afficher (et ne lire) que les mots-clés : noms, verbes à l'infinitif, adjectifs, nombres")
    p_live.add_argument("--color", action="store_true",
                        help="colorer les mots : rouge = négatif, vert = positif, d'autant plus vif que le mot est chargé")
    p_live.add_argument("--window", action="store_true",
                        help="faire tomber les mots dans une fenêtre (blocs colorés à attraper à la souris)")
    p_live.add_argument("--game", action="store_true",
                        help="jeu multijoueur : les joueurs effacent les mots en les tapant dans leur navigateur "
                             "(ouvre la fenêtre)")
    p_live.add_argument("--alert", action="store_true",
                        help="jouer un son quand un mot de la liste [alert] de config.toml est prononcé")

    p_cov = sub.add_parser("coverage", parents=[common], help="afficher les périodes enregistrées et les trous")
    p_cov.add_argument("--since", help="date de début AAAA-MM-JJ (heure locale)")
    theatre_cli.add_parser(sub, common)

    args = parser.parse_args(argv)
    try:
        cfg = load_config(args.config, args.source)
    except ValueError as e:
        parser.error(str(e))
    if getattr(args, "alert", False) and cfg.alert_sound and not cfg.alert_sound.is_file():
        parser.error(f"son d'alerte introuvable : {cfg.alert_sound} (clé sound de [alert] dans config.toml)")

    if args.command == "capture":
        from cnews_tts.capture import run_capture

        _setup_logging(cfg.logs_dir / "capture.log")
        try:
            run_capture(cfg)
        except KeyboardInterrupt:
            log.info("Arrêt demandé : capture terminée proprement.")
        except Exception:
            log.exception("Erreur fatale : capture arrêtée")
            return 1
    elif args.command == "transcribe":
        from cnews_tts.transcribe import run_transcribe

        _setup_logging(cfg.logs_dir / "transcribe.log")
        try:
            if run_transcribe(cfg, watch=args.watch).failed:
                return 1
        except KeyboardInterrupt:
            log.info("Arrêt demandé : transcription interrompue (le fichier en cours sera repris).")
    elif args.command == "follow":
        from cnews_tts.follow import run_follow

        try:
            run_follow(cfg.transcripts_dir, args.lines, keywords=cfg.alert_keywords if args.alert else (),
                       sound=cfg.alert_sound)
        except KeyboardInterrupt:
            pass
    elif args.command == "live":
        from cnews_tts.live import run_live

        _setup_logging(cfg.logs_dir / "live.log", console=False)
        try:
            run_live(cfg, cfg.alert_keywords if args.alert else (), speak=args.speak, condense=args.condense,
                     color=args.color,
                     window=args.window or args.game, game=args.game)
        except KeyboardInterrupt:
            pass
    elif args.command == "coverage":
        since = None
        if args.since:
            since = datetime.fromisoformat(args.since).replace(tzinfo=ZoneInfo(cfg.timezone))
        print(coverage_report(cfg.coverage_csv, cfg.timezone, since))
    elif args.command == "theatre":
        _setup_logging(cfg.theatre_dir / "logs" / "theatre.log", console=False)
        try:
            return theatre_cli.run(args, cfg)
        except KeyboardInterrupt:
            log.info("Arrêt demandé : theatre interrompu (la relance reprend là où le travail s'est arrêté).")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
