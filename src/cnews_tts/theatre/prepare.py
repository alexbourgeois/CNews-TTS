"""Étape 1 de la commande theatre : du fichier vidéo au dossier de travail prêt pour la distribution des rôles.

Chaque étape écrit son fichier et n'est pas refaite si ce fichier existe ; distribution.toml et script.txt ne sont
jamais réécrits.
"""

import functools
import gc
import json
import os
import shutil
from importlib.resources import files
from pathlib import Path
from typing import Callable

from cnews_tts.config import Config
from cnews_tts.media import probe_duration
from cnews_tts.theatre.casting import (Sample, pick_samples, cut_wav, voice_stats, write_casting_page,
                                       write_casting_template)
from cnews_tts.theatre.lines import build_lines
from cnews_tts.theatre.model import Line, Scene, Turn, Word, format_clock, load_json, save_json, write_text_atomic
from cnews_tts.theatre.scenes import detect_cuts, provisional_scenes, render_scene
from cnews_tts.theatre.video import audio_tracks, extract_audio, extract_frame
from cnews_tts.theatre.voices import number_voices
from cnews_tts.theatre.words import transcribe_words
from cnews_tts.theatre.workdir import Workdir

CONSIGNES = {"didascalies.md": "CONSIGNES-didascalies.md", "mise-en-page.md": "CONSIGNES-mise-en-page.md",
             "maquette.html": "maquette.html"}
_RANGE_KEYS = {"track": "la piste son", "start": "le début", "end": "la fin"}


def _clock(t: float | None) -> str:
    return "—" if t is None else format_clock(t)


def _check_params(w: Workdir, params: dict, redo: bool, out: Callable[[str], None]) -> bool:
    """Vrai si l'on peut continuer. Refuse de mélanger deux extraits ; --refaire efface les résultats calculés."""
    if w.params.exists() and not redo:
        old = json.loads(w.params.read_text(encoding="utf-8"))
        # Le dossier porte le nom du fichier : même nom mais autre taille, c'est une autre vidéo
        # (une vidéo déplacée garde sa taille).
        if old.get("size", params["size"]) != params["size"]:
            out(f"Le dossier {w.root} a été préparé pour une autre vidéo du même nom : {old['video']}.")
            out("Renommez cette vidéo-ci, ou relancez avec --refaire pour remplacer ce travail "
                "(supprimez alors aussi distribution.toml et script.txt, qui sont ceux de l'autre vidéo).")
            return False
        changed = [label for key, label in _RANGE_KEYS.items() if old.get(key) != params[key]]
        if changed:
            out(f"Le dossier {w.root} a été préparé avec un autre réglage ({', '.join(changed)} : "
                f"piste {old.get('track')}, de {_clock(old.get('start'))} à {_clock(old.get('end'))}).")
            out("Relancez avec --refaire pour tout recalculer (distribution.toml et script.txt sont gardés).")
            return False
    if redo:
        for path in (w.audio, w.params, w.words, w.turns, w.cuts, w.scenes, w.lines, w.casting_html):
            path.unlink(missing_ok=True)
        for folder in (w.scenes_dir, w.casting_dir):
            shutil.rmtree(folder, ignore_errors=True)
    return True


def _voices_changed(w: Workdir, bounds: dict, out: Callable[[str], None]) -> None:
    """Un nouveau nombre de voix demandé : refaire la séparation des voix et ce qui en dépend."""
    if not w.params.exists() or not w.turns.exists():
        return
    old = json.loads(w.params.read_text(encoding="utf-8"))
    if all(v is None for v in bounds.values()) or all(old.get(k) == v for k, v in bounds.items()):
        return
    out("Nouveau nombre de voix demandé : la séparation des voix est refaite (la transcription est gardée).")
    for path in (w.turns, w.lines, w.casting_html):
        path.unlink(missing_ok=True)
    shutil.rmtree(w.casting_dir, ignore_errors=True)
    if w.casting_toml.exists():
        out(f"Attention : {w.casting_toml.name} existe déjà et n'est pas réécrit ; "
            "les numéros de voix vont changer. "
            "Supprimez-le pour en obtenir un nouveau, pré-rempli.")


def _progress(out: Callable[[str], None], total: float) -> Callable[[float], None]:
    last = [-1]

    def report(done: float) -> None:
        pct = int(100 * done / total) if total > 0 else 100
        if pct // 10 > last[0] // 10:
            last[0] = pct
            out(f"  transcription : {min(pct, 100)} %")
    return report


def _transcribe(cfg: Config, w: Workdir, model, offset: float, out: Callable[[str], None]) -> tuple[list[Word], int]:
    loaded_here = model is None
    if loaded_here:
        from cnews_tts.transcribe import load_model

        out(f"Chargement du modèle Whisper {cfg.model}…")
        model = load_model(cfg)
    try:
        return transcribe_words(model, w.audio, cfg, offset=offset, progress=_progress(out, probe_duration(w.audio)))
    finally:
        if loaded_here:
            del model
            gc.collect()  # libère la mémoire vidéo avant la séparation des voix


def _casting(video: Path, w: Workdir, lines: list[Line], offset: float, out: Callable[[str], None]) -> None:
    stats = voice_stats(lines)
    samples: dict[str, list[Sample]] = {}
    for s in stats:
        samples[s.voice] = []
        for k, line in enumerate(pick_samples(lines, s.voice), 1):
            wav, jpg = f"{s.voice}-{k}.wav", f"{s.voice}-{k}.jpg"
            cut_wav(w.audio, line.start - offset, line.end - offset, w.casting_dir / wav)
            extract_frame(video, (line.start + line.end) / 2, w.casting_dir / jpg, width=480)
            samples[s.voice].append(Sample(line, f"{w.casting_dir.name}/{wav}", f"{w.casting_dir.name}/{jpg}"))
    write_casting_page(w.casting_html, stats, samples)
    if not write_casting_template(w.casting_toml, stats):
        out(f"{w.casting_toml.name} existe déjà : gardé tel quel.")


def _copy_consignes(w: Workdir) -> None:
    folder = files("cnews_tts.theatre") / "consignes"
    for source, target in CONSIGNES.items():
        write_text_atomic(w.root / target, (folder / source).read_text(encoding="utf-8"))


def run_prepare(cfg: Config, video: Path, track: int | None = None, start: float | None = None,
                end: float | None = None, min_voices: int | None = None, max_voices: int | None = None,
                redo: bool = False, model=None, diarizer=None, out: Callable[[str], None] = print) -> int:
    """0 : fait ; 2 : une action de l'utilisateur est attendue (message affiché) ; 1 : erreur."""
    video = Path(video)
    if not video.is_file():
        out(f"Vidéo introuvable : {video}")
        return 1
    try:
        tracks = audio_tracks(video)
    except RuntimeError as e:
        out(str(e))
        return 1
    if not tracks:
        out(f"{video.name} n'a aucune piste son : rien à transcrire.")
        return 1
    if track is None and len(tracks) > 1:
        out(f"{video.name} a {len(tracks)} pistes son :")
        for t in tracks:
            out(f"  {t.index} — {t.language or 'langue inconnue'} — {t.title or 'sans titre'}")
        out("Relancez avec --piste N (souvent la piste française, pas l'audiodescription).")
        return 2
    track = track or 0
    if track >= len(tracks):
        out(f"Piste son {track} inexistante : {video.name} a {len(tracks)} piste(s), numérotées à partir de 0.")
        return 1
    duration = probe_duration(video)
    offset = start or 0.0
    stop = duration if end is None else (min(end, duration) if duration else end)
    if stop is not None and stop <= offset:
        out(f"Rien à traiter : le début ({_clock(start)}) n'est pas avant la fin ({_clock(stop)}).")
        return 1

    w = Workdir.for_video(cfg.theatre_dir, video)
    params = {"video": str(video.resolve()), "size": video.stat().st_size, "track": track, "start": start, "end": end}
    if not _check_params(w, params, redo, out):
        return 2
    bounds = {"voices_min": min_voices, "voices_max": max_voices}
    _voices_changed(w, bounds, out)
    old = json.loads(w.params.read_text(encoding="utf-8")) if w.params.exists() else {}
    keep_bounds = {k: old.get(k) for k in bounds} if all(v is None for v in bounds.values()) else bounds
    write_text_atomic(w.params, json.dumps({**old, **params, **keep_bounds}, ensure_ascii=False, indent=1))
    t = cfg.theatre

    if not w.audio.exists():
        out(f"Extraction du son (piste {track}, de {_clock(offset)} à {_clock(stop)})…")
        extract_audio(video, w.audio, track=track, start=start, end=end)
    dropped = None
    if not w.words.exists():
        out("Transcription mot à mot (Whisper)…")
        words, dropped = _transcribe(cfg, w, model, offset, out)
        save_json(w.words, words)
    words = load_json(w.words, Word)
    if not w.turns.exists():
        out("Séparation des voix (pyannote)…")
        if diarizer is None:
            from cnews_tts.theatre.voices import diarize

            diarizer = functools.partial(diarize, device=cfg.device)
        try:
            raw = diarizer(w.audio, token=os.environ.get("HF_TOKEN", ""), min_speakers=min_voices,
                           max_speakers=max_voices)
        except RuntimeError as e:
            out(str(e))
            out("La transcription est gardée : la relance reprendra à la séparation des voix.")
            return 2
        save_json(w.turns, number_voices(raw, offset=offset))
    turns = load_json(w.turns, Turn)
    if not w.scenes.exists():
        out("Repérage des changements de plan et découpage en scènes provisoires…")
        cuts = detect_cuts(video, start, end, threshold=t.cut_threshold)
        write_text_atomic(w.cuts, json.dumps(cuts))
        save_json(w.scenes, provisional_scenes(cuts, words, offset, stop, t.scene_silence_s, t.min_scene_s))
    scenes = load_json(w.scenes, Scene)
    if not w.lines.exists():
        save_json(w.lines, build_lines(words, turns, [s.start for s in scenes], t.max_gap_s))
    lines = load_json(w.lines, Line)
    todo = [s for s in scenes if not (w.scene_dir(s.index) / "planche.jpg").exists()]
    for k, scene in enumerate(todo, 1):
        if k == 1 or k % 10 == 0 or k == len(todo):
            out(f"Planches-contact : {k}/{len(todo)}")
        render_scene(video, scene, w.scene_dir(scene.index), n=t.sheet_frames)
    if not w.casting_html.exists():
        out("Page de distribution des rôles (extraits sonores et images)…")
        _casting(video, w, lines, offset, out)
    _copy_consignes(w)

    voices = {line.voice for line in lines}
    doubtful = sum(line.doubtful for line in lines)
    out("")
    out(f"Traité : de {_clock(offset)} à {_clock(stop)} ({round((stop or 0) - offset)} s).")
    if dropped is not None:
        out(f"{len(words)} mots, {dropped} segment(s) écarté(s) (phrases inventées sur la musique ou le silence).")
    else:
        out(f"{len(words)} mots.")
    out(f"{len(lines)} répliques dont {doubtful} douteuse(s), {len(voices)} voix, "
        f"{len(scenes)} scène(s) provisoire(s).")
    if not words:
        out("Aucun mot n'a été reconnu : vérifiez la piste son, le début et la fin. "
            "Les fichiers sont écrits quand même.")
        return 0
    out(f"Ouvrez {w.casting_html}, remplissez {w.casting_toml.name}, puis lancez :\n"
        f"  python -m cnews_tts theatre script {w.root.name}")
    return 0
