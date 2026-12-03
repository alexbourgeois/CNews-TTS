"""Chemins du dossier de travail data/theatre/<nom>/ d'une vidéo."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Workdir:
    root: Path

    @classmethod
    def for_video(cls, theatre_dir: Path, video: Path) -> "Workdir":
        return cls(Path(theatre_dir) / Path(video).stem)

    @classmethod
    def named(cls, theatre_dir: Path, name: str) -> "Workdir":
        """Dossier existant ; sinon FileNotFoundError qui liste les dossiers disponibles."""
        root = Path(theatre_dir) / name
        if not root.is_dir():
            parent = Path(theatre_dir)
            known = sorted(p.name for p in parent.iterdir() if p.is_dir()) if parent.is_dir() else []
            listed = ", ".join(known) if known else "aucun (lancez d'abord « theatre prepare »)"
            raise FileNotFoundError(f"dossier de travail introuvable : {root} ; dossiers existants : {listed}")
        return cls(root)

    def scene_dir(self, index: int) -> Path:
        return self.scenes_dir / f"S{index:03d}"

    audio = property(lambda self: self.root / "audio.wav")
    params = property(lambda self: self.root / "prepare.json")
    words = property(lambda self: self.root / "mots.json")
    turns = property(lambda self: self.root / "tours.json")
    cuts = property(lambda self: self.root / "coupes.json")
    scenes = property(lambda self: self.root / "scenes.json")
    lines = property(lambda self: self.root / "repliques.json")
    scenes_dir = property(lambda self: self.root / "scenes")
    casting_dir = property(lambda self: self.root / "distribution")
    casting_html = property(lambda self: self.root / "distribution.html")
    casting_toml = property(lambda self: self.root / "distribution.toml")
    script = property(lambda self: self.root / "script.txt")
    proof_html = property(lambda self: self.root / "epreuve.html")
    layout_txt = property(lambda self: self.root / "mise-en-page.txt")
    script_backup = property(lambda self: self.root / "script.txt.avant-edition")
    video_copy = property(lambda self: self.root / "video.mp4")
