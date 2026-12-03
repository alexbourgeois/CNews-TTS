"""Lecture de config.toml."""

import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path


@dataclass(frozen=True)
class TheatreSettings:
    """Réglages de la commande theatre (section [theatre] de config.toml, facultative)."""

    max_gap_s: float = 2.0  # silence après une fin de phrase qui coupe une réplique
    scene_silence_s: float = 4.0  # silence de dialogue où un changement de plan peut ouvrir une scène
    min_scene_s: float = 20.0  # durée minimale d'une scène provisoire
    cut_threshold: float = 0.18  # sensibilité du repérage des changements de plan (0 à 1, plus bas = plus de plans)
    sheet_frames: int = 6  # vignettes par planche-contact
    doubt_logprob: float = -1.0  # segment douteux si avg_logprob est en dessous
    doubt_compression: float = 2.4  # … ou si compression_ratio est au-dessus
    doubt_no_speech: float = 0.6  # … ou si no_speech_prob est au-dessus


def _theatre_settings(raw: dict) -> TheatreSettings:
    defaults = TheatreSettings()
    values = {f.name: type(getattr(defaults, f.name))(raw[f.name]) for f in fields(TheatreSettings) if f.name in raw}
    return TheatreSettings(**values)


@dataclass(frozen=True)
class Config:
    source: str
    stream_url: str
    format_selector: str
    segment_seconds: int
    stall_timeout_s: float
    drift_tolerance_s: float
    data_dir: Path  # propre à la source : audio, transcriptions, journaux
    voices_dir: Path  # commun à toutes les sources
    model: str
    device: str
    compute_type: str
    language: str
    timezone: str
    hallucination_blacklist: tuple[str, ...]
    alert_keywords: tuple[str, ...] = ()
    live_model: str = "large-v3-turbo"
    alert_sound: Path | None = None
    speech_voice: str = "fr_FR-siwis-medium"
    window_lifetime_s: float = 10.0
    game_port: int = 8000
    theatre: TheatreSettings = field(default_factory=TheatreSettings)

    @property
    def theatre_dir(self) -> Path:
        """Dossiers de travail de la commande theatre, un par vidéo."""
        return self.voices_dir.parent / "theatre"

    @property
    def work_dir(self) -> Path:
        return self.data_dir / "work"

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"

    @property
    def transcripts_dir(self) -> Path:
        return self.data_dir / "transcripts"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def coverage_csv(self) -> Path:
        return self.data_dir / "coverage.csv"


def load_config(path: Path, source: str | None = None) -> Config:
    """source : nom d'une table [sources.<nom>] ; par défaut capture.source."""
    path = Path(path).resolve()
    with path.open("rb") as f:
        raw = tomllib.load(f)
    capture, paths, transcribe = raw["capture"], raw["paths"], raw["transcribe"]
    source = source or capture["source"]
    if source not in raw["sources"]:
        raise ValueError(f"source inconnue : {source} (sources de config.toml : {', '.join(raw['sources'])})")
    src = raw["sources"][source]
    root = path.parent / paths["data_dir"]
    sound = raw.get("alert", {}).get("sound")
    return Config(
        source=source,
        stream_url=src["url"],
        format_selector=src["format"],
        segment_seconds=int(capture["segment_minutes"]) * 60,
        stall_timeout_s=float(capture["stall_timeout_s"]),
        drift_tolerance_s=float(capture["drift_tolerance_s"]),
        data_dir=path.parent / src["data_dir"] if "data_dir" in src else root / source,
        voices_dir=root / "voices",
        model=transcribe["model"],
        device=transcribe["device"],
        compute_type=transcribe["compute_type"],
        language=transcribe["language"],
        timezone=transcribe["timezone"],
        hallucination_blacklist=tuple(transcribe["hallucination_blacklist"]),
        alert_keywords=tuple(raw.get("alert", {}).get("keywords", [])),
        live_model=raw.get("live", {}).get("model", "large-v3-turbo"),
        alert_sound=path.parent / sound if sound else None,
        speech_voice=raw.get("speech", {}).get("voice", "fr_FR-siwis-medium"),
        window_lifetime_s=float(raw.get("window", {}).get("lifetime_s", 10)),
        game_port=int(raw.get("game", {}).get("port", 8000)),
        theatre=_theatre_settings(raw.get("theatre", {})),
    )
