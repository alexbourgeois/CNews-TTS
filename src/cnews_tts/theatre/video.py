"""Le fichier vidéo : pistes son, extraction de l'audio, image à un instant (ffmpeg / ffprobe)."""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Track:
    index: int  # rang parmi les pistes son, à partir de 0 (pour -map 0:a:<index>)
    language: str
    title: str


def parse_tracks(ffprobe_json: str) -> list[Track]:
    streams = json.loads(ffprobe_json).get("streams", [])
    return [Track(k, s.get("tags", {}).get("language", ""), s.get("tags", {}).get("title", ""))
            for k, s in enumerate(streams)]


def audio_tracks(video: Path) -> list[Track]:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index:stream_tags=language,title",
         "-of", "json", str(video)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe ne sait pas lire {video} : {_tail(result.stderr)}")
    return parse_tracks(result.stdout or "{}")


def _tail(stderr: str, lines: int = 5) -> str:
    return "\n".join(stderr.strip().splitlines()[-lines:])


def _run_ffmpeg(args: list[str]) -> None:
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-y", *args],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"échec de ffmpeg :\n{_tail(result.stderr)}")


def extract_audio(video: Path, out_wav: Path, track: int = 0, start: float | None = None,
                  end: float | None = None) -> None:
    """wav mono 16 kHz 16 bits de la piste `track`, éventuellement limité à [start, end] (heures du fichier)."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_wav.with_name(out_wav.stem + ".tmp.wav")
    seek = ["-ss", f"{start:.3f}"] if start else []
    stop = ["-t", f"{end - (start or 0.0):.3f}"] if end is not None else []
    _run_ffmpeg([*seek, "-i", str(video), *stop, "-map", f"0:a:{track}", "-vn", "-ac", "1", "-ar", "16000",
                 "-c:a", "pcm_s16le", str(tmp)])
    tmp.replace(out_wav)


def extract_frame(video: Path, t: float, out_jpg: Path, width: int = 960) -> None:
    """Image de la vidéo à l'instant t (heure du fichier), réduite à `width` pixels de large."""
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    _run_ffmpeg(["-ss", f"{max(t, 0.0):.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={width}:-2",
                 "-q:v", "3", str(out_jpg)])
