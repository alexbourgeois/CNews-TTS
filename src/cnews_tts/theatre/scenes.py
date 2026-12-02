"""Scènes provisoires (changements de plan tombant dans un silence de dialogue) et planches-contact."""

import math
import re
import subprocess
from pathlib import Path

from cnews_tts.theatre.model import Scene, Word, format_clock
from cnews_tts.theatre.video import extract_frame

_PTS = re.compile(r"\bpts_time:\s*(-?\d+(?:\.\d+)?)")


def parse_showinfo(stderr: str) -> list[float]:
    """Les pts_time des lignes écrites par le filtre showinfo de ffmpeg."""
    return [float(m.group(1)) for line in stderr.splitlines() if "showinfo" in line
            for m in [_PTS.search(line)] if m]


def detect_cuts(video: Path, start: float | None, end: float | None, threshold: float = 0.35) -> list[float]:
    """Heures (depuis le début du fichier) des changements de plan repérés par ffmpeg."""
    seek = ["-ss", f"{start:.3f}"] if start else []
    span = ["-t", f"{end - (start or 0.0):.3f}"] if end is not None else []
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", *seek, *span, "-i", str(video), "-an",
           "-vf", f"scale=320:-2,select='gt(scene,{threshold})',showinfo", "-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        tail = "\n".join(result.stderr.strip().splitlines()[-5:])
        raise RuntimeError(f"échec de ffmpeg (changements de plan) :\n{tail}")
    return [round(t + (start or 0.0), 3) for t in parse_showinfo(result.stderr)]


def provisional_scenes(cuts: list[float], words: list[Word], start: float, end: float, silence_s: float = 4.0,
                       min_scene_s: float = 20.0) -> list[Scene]:
    """Découpage provisoire de [start, end] en scènes.

    Chaque silence de dialogue d'au moins `silence_s` qui contient un changement de plan donne une frontière (le
    changement le plus proche du milieu du silence) ; une frontière trop proche de la précédente est ignorée, une
    dernière scène trop courte rejoint la précédente.
    """
    if not words:
        return [Scene(1, start, end)]
    spans = [(start, start), *sorted((w.start, w.end) for w in words), (end, end)]
    candidates = []
    for (_, quiet_from), (quiet_to, _) in zip(spans, spans[1:]):
        if quiet_to - quiet_from < silence_s:
            continue
        inside = [c for c in cuts if quiet_from <= c <= quiet_to]
        if inside:
            middle = (quiet_from + quiet_to) / 2
            candidates.append(min(inside, key=lambda c: abs(c - middle)))
    bounds = [start]
    for c in candidates:
        if c - bounds[-1] >= min_scene_s:
            bounds.append(c)
    if len(bounds) > 1 and end - bounds[-1] < min_scene_s:
        bounds.pop()
    bounds.append(end)
    return [Scene(k, a, b) for k, (a, b) in enumerate(zip(bounds, bounds[1:]), 1)]


def sheet_times(scene: Scene, n: int = 6) -> list[float]:
    """n instants répartis dans la scène (au milieu de n tranches égales)."""
    step = (scene.end - scene.start) / n
    return [round(scene.start + (k + 0.5) * step, 3) for k in range(n)]


def _font(size: int):
    from PIL import ImageFont

    for name in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def make_sheet(frames: list[tuple[Path, str]], out: Path, columns: int = 3, thumb_width: int = 480) -> None:
    """Planche-contact : vignettes en grille, chacune avec son étiquette sur un cartouche sombre en haut à gauche."""
    from PIL import Image, ImageDraw

    thumbs = []
    for path, label in frames:
        with Image.open(path) as img:
            img = img.convert("RGB")
            height = round(img.height * thumb_width / img.width)
            thumbs.append((img.resize((thumb_width, height)), label))
    cell_h = max(t.height for t, _ in thumbs)
    rows = math.ceil(len(thumbs) / columns)
    sheet = Image.new("RGB", (columns * thumb_width, rows * cell_h), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    font = _font(max(14, thumb_width // 20))
    for k, (thumb, label) in enumerate(thumbs):
        x, y = k % columns * thumb_width, k // columns * cell_h
        sheet.paste(thumb, (x, y))
        left, top, right, bottom = draw.textbbox((x + 8, y + 6), label, font=font)
        draw.rectangle((left - 5, top - 4, right + 5, bottom + 4), fill=(0, 0, 0))
        draw.text((x + 8, y + 6), label, font=font, fill=(255, 255, 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".tmp.jpg")
    sheet.save(tmp, quality=85)
    tmp.replace(out)


def render_scene(video: Path, scene: Scene, folder: Path, n: int = 6) -> None:
    """Images pleines HH-MM-SS.jpg aux n instants de la scène, puis planche.jpg qui les regroupe."""
    frames = []
    for t in sheet_times(scene, n):
        clock = format_clock(t)
        image = folder / f"{clock.replace(':', '-')}.jpg"
        extract_frame(video, t, image)
        frames.append((image, clock))
    make_sheet(frames, folder / "planche.jpg")
