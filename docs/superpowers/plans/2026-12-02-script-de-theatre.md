# Script de théâtre à partir d'un épisode — plan de construction

> **For agentic workers:** REQUIRED SUB-SKILL: Use executing-plans to implement this plan task-by-task, in a single session, **without subagents** (décision de l'utilisateur). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** une commande `theatre` qui transforme un mp4 en fichier de script de théâtre relisible (répliques attribuées, scènes provisoires, images), plus les consignes qui permettent à une IA d'écrire les didascalies puis de mettre en page dans DesignCraft.

**Architecture:** un sous-paquet `cnews_tts.theatre` fait de modules courts. La logique (mots → voix → répliques, distribution, fichier du script, typographie) est pure et testée ; Whisper, la séparation des voix et ffmpeg sont derrière des fonctions injectables. Chaque étape écrit ses résultats dans `data/theatre/<nom>/` et ne recalcule pas ce qui existe.

**Tech Stack:** Python 3.12, faster-whisper (déjà là), pyannote.audio (à faire cohabiter, tâche 1), ffmpeg / ffprobe, Pillow (planches-contact), `tomllib`, `wave`, pytest. DesignCraft par son MCP pour la tâche 13.

**Spec:** `docs/superpowers/specs/2026-12-02-script-de-theatre-design.md` — à lire avant de commencer ; le plan en découle et ne la répète pas.

## Contexte pour la session qui exécute

- Le travail se fait sur la branche `theatre`, déjà créée ; la conception et ce plan y sont enregistrés. Un commit par tâche, sur cette branche.
- L'utilisateur écrit en français et n'est pas développeur de métier sur ces sujets : lui parler simplement, sans jargon.
- Une seule session fait tout, sans sous-agent. Là où une relecture « à froid » aiderait, relire soi-même le fichier seul, comme si on ne connaissait pas le projet.
- Trois moments demandent l'utilisateur : la tâche 1 (compte et jeton Hugging Face), la tâche 13 (un fichier vidéo pour l'essai, puis son avis sur le rendu), et tout blocage prévu par la spec (« en parler à l'utilisateur »). En dehors de ces moments, avancer sans demander.
- Le MCP de DesignCraft est déclaré pour tous les projets (`designcraft`, chemin complet de `designcraft-cli.exe`). S'il manque au démarrage de la tâche 13, le dire à l'utilisateur plutôt que de contourner.
- `test.aac`, à la racine, est un fichier de l'utilisateur non suivi par git : lecture seule, ne pas l'ajouter au dépôt.
- La maquette choisie par l'utilisateur est dans `.superpowers/brainstorm/767-1796238410/content/mise-en-page.html` (dossier ignoré par git) : la tâche 12 la copie dans le paquet.

## Global Constraints

- Ne rien casser de l'existant : `live`, `capture`, `transcribe`, `follow`, et toute la suite `pytest` actuelle, restent verts après chaque tâche.
- Style du projet : identifiants en anglais, docstrings et messages en français, modules courts, lignes ≤ 120 caractères, modèles lourds importés tard et injectables (`model=`, `diarizer=`).
- Dépendances de la fonctionnalité dans un extra `theatre` de `pyproject.toml` ; aucun logiciel système en plus de ffmpeg.
- Mémoire vidéo 8 Go : Whisper et la séparation des voix tournent l'un après l'autre, le premier libéré avant le second.
- Jeton Hugging Face lu dans la variable d'environnement `HF_TOKEN`, jamais écrit dans un fichier du dépôt.
- Toutes les heures sont en secondes **depuis le début du fichier vidéo**, y compris quand on ne traite qu'un extrait.
- Aucune commande n'écrase `distribution.toml` ni `script.txt` s'ils existent (sauf `script --force`).
- Whisper `large-v3` (`cfg.model`), `language=cfg.language`, `vad_filter=True`, `condition_on_previous_text=False`, `word_timestamps=True`.
- Fichiers texte en UTF-8 ; écritures par fichier `.tmp` puis `os.replace`.
- Les tests n'utilisent que des textes inventés ; aucun extrait de l'épisode n'entre dans le dépôt (`data/` est ignoré par git).

## Écarts assumés par rapport à la spec

- **Scènes provisoires** : découpage par changements de plan tombant dans un silence de dialogue ; pas de regroupement par ressemblance d'image (la spec laisse l'heuristique au constructeur et demande seulement de ne pas être absurde). À ajouter seulement si l'essai de la tâche 13 montre un découpage inutilisable.
- **Forme structurée** : un seul fichier, le texte balisé `mise-en-page.txt` (la spec le permet).

## Review Focus

1. **Vidéo à plusieurs pistes son, ou sans piste son** : `prepare` liste les pistes et s'arrête (code 2) ou dit qu'il n'y a pas de son ; jamais de travail sur une piste choisie au hasard. → tests tâches 3 et 11.
2. **`prepare` relancé avec un autre début, une autre fin ou une autre piste** alors que des résultats existent : refus avec un message qui propose `--refaire` ; jamais de mélange de deux extraits. → test tâche 11.
3. **Fichier du script corrigé à la main** : ligne mal formée → erreur avec le numéro de ligne ; réplique contenant `: `, des parenthèses ou une accolade ; nom à plusieurs mots (`LE JUGE`) ; ligne ajoutée sans repère de voix. → tests tâche 9.
4. **Caractères spéciaux** : `<`, `&`, guillemets dans les pages HTML (distribution, épreuve) ; une réplique qui contiendrait `@@` ou `⟦` dans le fichier balisé. → tests tâches 8 et 10.
5. **Distribution incomplète ou fausse** : voix absente du fichier, clé inconnue (`V99`), TOML invalide, toutes les voix écartées, scène sans aucune réplique, extrait sans aucun mot. → tests tâches 8, 9 et 11.

---

## Structure des fichiers

```
src/cnews_tts/theatre/
  __init__.py
  model.py        Word, Turn, Line, Scene ; heures ; lecture/écriture JSON
  workdir.py      chemins du dossier de travail
  video.py        pistes son, extraction audio, image à un instant
  words.py        transcription mot à mot
  voices.py       séparation des voix (pyannote) et numérotation V01…
  scenes.py       changements de plan, scènes provisoires, planches-contact
  lines.py        mots + tours de parole → répliques
  casting.py      statistiques par voix, extraits, distribution.toml, page HTML
  playscript.py   modèle de la pièce, lecture/écriture de script.txt
  typo.py         typographie française
  proof.py        épreuve HTML et texte balisé pour la mise en page
  prepare.py      enchaînement de l'étape 1
  cli.py          sous-commandes prepare / script / epreuve
  consignes/didascalies.md, mise-en-page.md, maquette.html
tests/theatre/test_<module>.py
```

Dossier de travail `data/theatre/<nom>/` : `audio.wav`, `prepare.json`, `mots.json`, `tours.json`, `coupes.json`, `scenes.json`, `repliques.json`, `scenes/S001/planche.jpg` et `scenes/S001/00-12-31.jpg`, `distribution.html`, `distribution/V01-1.wav`, `distribution/V01-1.jpg`, `distribution.toml`, `script.txt`, `CONSIGNES-didascalies.md`, `CONSIGNES-mise-en-page.md`, `maquette.html`, `epreuve.html`, `mise-en-page.txt`.

---

### Task 1 : Faire cohabiter la séparation des voix avec l'existant

Tâche de levée de risque, sans cycle de test unitaire. **Demande une action de l'utilisateur** (compte Hugging Face, acceptation des conditions du modèle, `HF_TOKEN`) : la lui demander dès le début.

**Files:**
- Modify: `pyproject.toml` (extra `theatre`)
- Create: `src/cnews_tts/theatre/__init__.py`, `src/cnews_tts/theatre/voices.py` (fonction `diarize` seule)

**Interfaces:**
- Produces: `diarize(wav: Path, token: str, min_speakers: int | None = None, max_speakers: int | None = None, device: str = "cuda") -> list[tuple[float, float, str]]` — tours de parole bruts `(début, fin, étiquette)`, triés par début, heures relatives au début du wav.

- [ ] **Step 1 : État de départ.** `.\.venv\Scripts\python -m pytest -q` → tout vert ; noter le nombre de tests. `.\.venv\Scripts\python -m pip freeze > <scratch>\avant.txt`.
- [ ] **Step 2 : Lire la documentation actuelle de pyannote.audio** (dépôt GitHub et fiche du modèle sur Hugging Face) : nom du pipeline de séparation des voix recommandé aujourd'hui, nom du paramètre du jeton, version de PyTorch demandée. Ne pas se fier à sa mémoire.
- [ ] **Step 3 : Installer** `pyannote.audio` dans `.venv` avec la roue PyTorch CUDA correspondante. Comparer `pip freeze` à `avant.txt` : `ctranslate2`, `faster-whisper`, `numpy`, `av`, `onnxruntime` ne doivent pas avoir changé de version sans raison ; si l'un bouge, le noter.
- [ ] **Step 4 : Vérifier l'existant.** `pytest -q` → même nombre de tests verts. Puis, dans un même processus Python : charger `transcribe.load_model(cfg)` sur `cuda`, transcrire `test.aac` (fichier de l'utilisateur à la racine, en lecture seule), libérer le modèle (`del` + `gc.collect()` + `torch.cuda.empty_cache()`), puis lancer la séparation des voix sur le même son converti en wav 16 kHz mono. Attendu : du texte, puis au moins un tour de parole, sans erreur de DLL CUDA.
- [ ] **Step 5 : Si la cohabitation échoue**, appliquer la spec dans l'ordre : (a) séparation des voix dans un processus à part lancé par `subprocess` avec un second environnement `.venv-voices`, `diarize` gardant la même signature ; (b) bibliothèque sans PyTorch sur onnxruntime. Revenir à `avant.txt` avant d'essayer (a). Si ni (a) ni (b) ne marche, s'arrêter et en parler à l'utilisateur.
- [ ] **Step 6 : Écrire `diarize`** selon la voie retenue ; la docstring du module dit en deux lignes quelle voie et pourquoi. Sans `HF_TOKEN` : `RuntimeError("Jeton Hugging Face manquant : définissez la variable d'environnement HF_TOKEN (voir README)")`.
- [ ] **Step 7 : `pyproject.toml`** : `theatre = ["pyannote.audio", "pillow"]` dans `[project.optional-dependencies]` (versions épinglées telles qu'installées si une borne a été nécessaire), et `cnews_tts = ["*.html", "theatre/consignes/*"]` dans `package-data`.
- [ ] **Step 8 : Commit** `feat(theatre): séparation des voix, cohabitation avec faster-whisper vérifiée`.

---

### Task 2 : Modèle, heures, dossier de travail, réglages

**Files:**
- Create: `src/cnews_tts/theatre/model.py`, `src/cnews_tts/theatre/workdir.py`
- Modify: `src/cnews_tts/config.py`, `config.toml`
- Test: `tests/theatre/test_model.py`, `tests/theatre/test_workdir.py`, `tests/test_config.py`

**Interfaces:**
- Produces, dans `model.py` (dataclasses `frozen=True`) :
  - `Word(start: float, end: float, text: str, doubtful: bool = False)`
  - `Turn(start: float, end: float, voice: str)` — `voice` de la forme `V01`
  - `Line(start: float, end: float, voice: str, text: str, doubtful: bool = False)`
  - `Scene(index: int, start: float, end: float)` — `index` à partir de 1
  - `parse_clock(text: str) -> float`, `format_clock(seconds: float) -> str`
  - `save_json(path: Path, items: list) -> None` (atomique), `load_json(path: Path, cls: type) -> list`
- Produces, dans `workdir.py` : `Workdir(root: Path)` avec les propriétés `audio`, `params`, `words`, `turns`, `cuts`, `scenes`, `lines`, `scenes_dir`, `casting_dir`, `casting_html`, `casting_toml`, `script`, `proof_html`, `layout_txt` (noms de fichiers de la section « Structure »), `scene_dir(index: int) -> Path`, et `Workdir.for_video(theatre_dir: Path, video: Path) -> Workdir`, `Workdir.named(theatre_dir: Path, name: str) -> Workdir`.
- Produces, dans `config.py` : `TheatreSettings(max_gap_s=2.0, scene_silence_s=4.0, min_scene_s=20.0, sheet_frames=6, doubt_logprob=-1.0, doubt_compression=2.4, doubt_no_speech=0.6)` ; `Config.theatre: TheatreSettings` (défaut si la section `[theatre]` manque) ; `Config.theatre_dir -> Path` = `voices_dir.parent / "theatre"`.

- [ ] **Step 1 : Tests**

```python
def test_clock():
    assert parse_clock("01:02:03") == 3723.0 and parse_clock("02:03") == 123.0 and parse_clock("75") == 75.0
    assert format_clock(3723.9) == "01:02:03" and format_clock(0) == "00:00:00"
    with pytest.raises(ValueError):
        parse_clock("1h02")

def test_json_roundtrip(tmp_path):
    words = [Word(0.5, 0.9, " Bonjour", True), Word(1.0, 1.2, " là.")]
    save_json(tmp_path / "mots.json", words)
    assert load_json(tmp_path / "mots.json", Word) == words
    assert not list(tmp_path.glob("*.tmp"))

def test_workdir(tmp_path):
    w = Workdir.for_video(tmp_path, Path("D:/videos/Épisode 1.mp4"))
    assert w.root == tmp_path / "Épisode 1" and w.script.name == "script.txt"
    assert w.scene_dir(12) == w.root / "scenes" / "S012"
    with pytest.raises(FileNotFoundError, match="Épisode 1"):   # le message liste les dossiers existants
        w.root.mkdir(parents=True); Workdir.named(tmp_path, "episode2")
```

Dans `tests/test_config.py` : `cfg.theatre.max_gap_s == 2.0`, `cfg.theatre_dir == REPO / "data" / "theatre"`, et une section `[theatre]\nmax_gap_s = 3.5` ajoutée à une copie de `config.toml` donne `3.5` en gardant les autres défauts.

- [ ] **Step 2 :** lancer, voir échouer. **Step 3 :** écrire le code ; ajouter à `config.toml` une section `[theatre]` commentée ligne par ligne avec les valeurs par défaut. **Step 4 :** `pytest tests/theatre tests/test_config.py -q` vert. **Step 5 :** commit `feat(theatre): modèle, heures, dossier de travail, réglages`.

---

### Task 3 : Le fichier vidéo — pistes, audio, images

**Files:** Create `src/cnews_tts/theatre/video.py` · Test `tests/theatre/test_video.py`

**Interfaces:**
- Produces :
  - `Track(index: int, language: str, title: str)` — `index` = rang parmi les pistes son, à partir de 0 (pour `-map 0:a:<index>`)
  - `parse_tracks(ffprobe_json: str) -> list[Track]` ; `audio_tracks(video: Path) -> list[Track]`
  - `extract_audio(video: Path, out_wav: Path, track: int = 0, start: float | None = None, end: float | None = None) -> None` — wav mono 16 kHz 16 bits ; lève `RuntimeError` avec la fin de la sortie d'erreur de ffmpeg en cas d'échec
  - `extract_frame(video: Path, t: float, out_jpg: Path, width: int = 960) -> None`
- Consumes : `media.probe_duration`.

- [ ] **Step 1 : Tests** (fichiers fabriqués par ffmpeg `lavfi`, comme `tests/test_transcribe.py`)

```python
def test_parse_tracks():
    js = json.dumps({"streams": [{"index": 1, "tags": {"language": "fre", "title": "Français"}},
                                 {"index": 2, "tags": {"language": "qad"}}, {"index": 3}]})
    assert parse_tracks(js) == [Track(0, "fre", "Français"), Track(1, "qad", ""), Track(2, "", "")]

def test_tracks_audio_and_frame(tmp_path):   # vidéo de 6 s, deux pistes son
    v = make_video(tmp_path, seconds=6, audio_tracks=2)
    assert len(audio_tracks(v)) == 2
    extract_audio(v, tmp_path / "a.wav", track=1, start=2.0, end=5.0)
    with wave.open(str(tmp_path / "a.wav")) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        assert abs(w.getnframes() / 16000 - 3.0) < 0.1
    extract_frame(v, 3.0, tmp_path / "f.jpg", width=320)
    assert (tmp_path / "f.jpg").stat().st_size > 0

def test_video_without_audio(tmp_path):
    assert audio_tracks(make_video(tmp_path, seconds=2, audio_tracks=0)) == []
```

`make_video` vit dans `tests/theatre/conftest.py` (`testsrc` + `sine`, `-map`, `-shortest`) ; les tâches suivantes le réutilisent.

- [ ] **Step 2 :** échec. **Step 3 :** code : `ffprobe -v error -select_streams a -show_entries stream=index:stream_tags=language,title -of json` ; `extract_frame` place `-ss` avant `-i`. **Step 4 :** vert. **Step 5 :** commit `feat(theatre): pistes son, extraction audio et images`.

---

### Task 4 : Transcription mot à mot

**Files:** Create `src/cnews_tts/theatre/words.py` · Test `tests/theatre/test_words.py`

**Interfaces:**
- Consumes : `Word`, `TheatreSettings`, `hallucinations.is_hallucination`.
- Produces : `transcribe_words(model, wav: Path, cfg: Config, offset: float = 0.0, progress: Callable[[float], None] | None = None) -> tuple[list[Word], int]` — `(mots, nombre de segments écartés)` ; `progress` reçoit la fin de chaque segment, en secondes du wav.

- [ ] **Step 1 : Tests** avec un faux modèle rendant des segments à `words` (`SimpleNamespace(start, end, word)`)

```python
def test_words_offset_doubt_and_blacklist(cfg):
    segs = [seg(" Bonjour à tous.", [(0.0, 0.4, " Bonjour"), (0.4, 0.5, " à"), (0.5, 0.9, " tous.")]),
            seg(" Sous-titrage ST' 501", [(5.0, 6.0, " Sous-titrage")]),
            seg(" Euh oui.", [(9.0, 9.2, " Euh"), (9.2, 9.5, " oui.")], avg_logprob=-1.4)]
    model = FakeModel(segs)
    words, dropped = transcribe_words(model, Path("a.wav"), cfg, offset=600.0)
    assert dropped == 1
    assert [(w.start, w.text, w.doubtful) for w in words] == [
        (600.0, " Bonjour", False), (600.4, " à", False), (600.5, " tous.", False),
        (609.0, " Euh", True), (609.2, " oui.", True)]
    kw = model.calls[0]
    assert kw["word_timestamps"] is True and kw["vad_filter"] is True and kw["language"] == "fr"
    assert kw["condition_on_previous_text"] is False

def test_doubt_thresholds(cfg):   # un seul critère suffit
    for extra in ({"compression_ratio": 2.5}, {"no_speech_prob": 0.7}):
        words, _ = transcribe_words(FakeModel([seg(" Oui.", [(0, 1, " Oui.")], **extra)]), Path("a.wav"), cfg)
        assert words[0].doubtful
```

- [ ] **Step 2 :** échec. **Step 3 :** code. **Step 4 :** vert. **Step 5 :** commit `feat(theatre): transcription mot à mot avec marque de doute`.

---

### Task 5 : Numérotation des voix

**Files:** Modify `src/cnews_tts/theatre/voices.py` · Test `tests/theatre/test_voices.py`

**Interfaces:**
- Consumes : `diarize` (tâche 1), `Turn`.
- Produces : `number_voices(raw: list[tuple[float, float, str]], offset: float = 0.0) -> list[Turn]` — `V01` est la voix au plus grand temps de parole total, puis `V02`… ; à égalité, celle qui parle la première ; tours triés par début, heures décalées de `offset`.

- [ ] **Step 1 : Test**

```python
def test_number_voices():
    raw = [(0.0, 2.0, "SPEAKER_01"), (2.0, 9.0, "SPEAKER_00"), (9.0, 10.0, "SPEAKER_01"), (10.0, 13.0, "SPEAKER_02")]
    assert number_voices(raw, offset=100.0) == [Turn(100.0, 102.0, "V02"), Turn(102.0, 109.0, "V01"),
                                                Turn(109.0, 110.0, "V02"), Turn(110.0, 113.0, "V03")]
    assert number_voices([]) == []
```

(`SPEAKER_01` et `SPEAKER_02` ont 3 s chacun : `SPEAKER_01` parle le premier, il est `V02`.)

- [ ] **Step 2–5 :** échec, code, vert, commit `feat(theatre): numérotation des voix par temps de parole`.

---

### Task 6 : Scènes provisoires et planches-contact

**Files:** Create `src/cnews_tts/theatre/scenes.py` · Test `tests/theatre/test_scenes.py`

**Interfaces:**
- Consumes : `Word`, `Scene`, `extract_frame`, `format_clock`.
- Produces :
  - `parse_showinfo(stderr: str) -> list[float]` — les `pts_time:` des lignes `showinfo`
  - `detect_cuts(video: Path, start: float | None, end: float | None, threshold: float = 0.35) -> list[float]` — heures depuis le début du fichier
  - `provisional_scenes(cuts: list[float], words: list[Word], start: float, end: float, silence_s: float = 4.0, min_scene_s: float = 20.0) -> list[Scene]`
  - `sheet_times(scene: Scene, n: int = 6) -> list[float]`
  - `make_sheet(frames: list[tuple[Path, str]], out: Path, columns: int = 3, thumb_width: int = 480) -> None` — `(image, étiquette)` ; l'étiquette est incrustée en haut à gauche de la vignette, lisible sur fond clair comme sombre
  - `render_scene(video: Path, scene: Scene, folder: Path, n: int = 6) -> None` — écrit `HH-MM-SS.jpg` × n et `planche.jpg`

**Règle des scènes provisoires :**
1. Un *silence* est un intervalle entre la fin d'un mot et le début du suivant d'au moins `silence_s` (le début et la fin de l'extrait comptent comme des mots de durée nulle).
2. Chaque silence qui contient au moins un changement de plan donne une frontière : le changement de plan le plus proche du milieu du silence.
3. Les frontières sont parcourues dans l'ordre ; une frontière à moins de `min_scene_s` de la précédente (ou du début) est ignorée ; une dernière scène plus courte que `min_scene_s` est fusionnée avec la précédente.
4. Les scènes couvrent `[start, end]` sans trou, numérotées à partir de 1. Sans aucun mot : une seule scène.

- [ ] **Step 1 : Tests**

```python
def test_parse_showinfo():
    err = "[Parsed_showinfo_2 @ 0x1] n:   0 pts:  90 pts_time:12.48 duration...\nbruit\n[Parsed_showinfo_2 @ 0x1] n:1 pts_time:31.2 x"
    assert parse_showinfo(err) == [12.48, 31.2]

def words_at(*spans):   # (début, fin) de blocs de parole continus, un mot par seconde
    return [Word(float(t), t + 0.9, " mot") for a, b in spans for t in range(a, b)]

def test_provisional_scenes():
    words = words_at((0, 40), (50, 100), (103, 160))          # silences : 40–50, 100–103 (trop court)
    cuts = [10.0, 44.0, 47.0, 101.0, 130.0]                   # 44 et 47 dans le silence ; milieu = 45
    assert provisional_scenes(cuts, words, 0.0, 170.0) == [Scene(1, 0.0, 44.0), Scene(2, 44.0, 170.0)]

def test_short_scenes_and_no_words():
    words = words_at((0, 10), (15, 20), (26, 90))             # frontières candidates à 12 et 23 : trop proches du début / l'une de l'autre
    assert provisional_scenes([12.0, 23.0], words, 0.0, 90.0) == [Scene(1, 0.0, 23.0), Scene(2, 23.0, 90.0)]
    assert provisional_scenes([5.0], [], 0.0, 60.0) == [Scene(1, 0.0, 60.0)]

def test_sheet_times_and_sheet(tmp_path):
    assert sheet_times(Scene(1, 100.0, 160.0), n=6) == [105.0, 115.0, 125.0, 135.0, 145.0, 155.0]
    frames = [(solid_jpg(tmp_path, i, size=(960, 540)), f"00:00:0{i}") for i in range(5)]
    make_sheet(frames, tmp_path / "planche.jpg")
    assert Image.open(tmp_path / "planche.jpg").size == (1440, 540)   # 3 colonnes de 480×270, 2 rangées

def test_detect_cuts_on_real_file(tmp_path):                   # 3 s d'une couleur puis 3 s d'une autre
    cuts = detect_cuts(two_color_video(tmp_path), None, None)
    assert len(cuts) == 1 and abs(cuts[0] - 3.0) < 0.2
```

(Dans le deuxième test : la frontière à 12 est à moins de 20 s du début, donc ignorée ; celle à 23 est gardée.)

- [ ] **Step 2 :** échec. **Step 3 :** code ; `detect_cuts` : `ffmpeg -ss/-to -i video -an -vf "scale=320:-2,select='gt(scene,T)',showinfo" -f null -`, puis `+ start`. **Step 4 :** vert. **Step 5 :** commit `feat(theatre): scènes provisoires et planches-contact`.

---

### Task 7 : Des mots aux répliques

**Files:** Create `src/cnews_tts/theatre/lines.py` · Test `tests/theatre/test_lines.py`

**Interfaces:**
- Consumes : `Word`, `Turn`, `Line`.
- Produces :
  - `assign_voices(words: list[Word], turns: list[Turn]) -> list[str]` — voix du tour qui contient le milieu du mot, sinon du tour le plus proche ; `"V00"` s'il n'y a aucun tour
  - `smooth_islands(words: list[Word], voices: list[str]) -> list[str]`
  - `build_lines(words: list[Word], turns: list[Turn], scene_starts: list[float], max_gap_s: float = 2.0) -> list[Line]`

**Règles :**
- *Îlot* : un mot seul dont la voix diffère de ses deux voisins, eux-mêmes de la même voix, prend leur voix — sauf si le mot précédent finit une phrase (`.`, `?`, `!`, `…`) **et** que le mot lui-même en finit une (c'est alors une vraie réplique d'un mot : « Oui. »).
- Une réplique se termine : quand la voix change ; quand l'écart avec le mot suivant dépasse `max_gap_s` et que le mot finit une phrase ; quand un début de scène tombe entre deux mots (`mot.end <= début_de_scène <= suivant.start`, ou le suivant commence après).
- `text` = concaténation des `Word.text`, espaces de bord retirés ; `doubtful` si un mot l'est ; `start` / `end` = premier et dernier mot.

- [ ] **Step 1 : Tests**

```python
T = [Turn(0.0, 3.0, "V01"), Turn(3.0, 6.0, "V02"), Turn(8.0, 20.0, "V01")]

def w(start, text, doubtful=False):
    return Word(start, start + 0.4, " " + text, doubtful)

def test_assign_nearest_turn():
    assert assign_voices([w(1.0, "a"), w(6.5, "b"), w(7.5, "c")], T) == ["V01", "V02", "V01"]
    assert assign_voices([w(1.0, "a")], []) == ["V00"]

def test_island_rejoins_sentence_but_one_word_answer_stays():
    words = [w(0.0, "Tu"), w(0.5, "viens"), w(1.0, "ce"), w(1.5, "soir ?")]
    assert smooth_islands(words, ["V01", "V01", "V02", "V01"]) == ["V01"] * 4
    words = [w(0.0, "Tu"), w(0.5, "viens ?"), w(1.0, "Oui."), w(1.5, "Bien.")]
    assert smooth_islands(words, ["V01", "V01", "V02", "V01"]) == ["V01", "V01", "V02", "V01"]

def test_build_lines():
    words = [w(0.0, "Tu"), w(0.5, "viens ?"), w(3.2, "Oui."), w(8.5, "Bien.", True), w(9.0, "On"),
             w(12.0, "y"), w(12.5, "va."), w(14.2, "Allez.")]
    lines = build_lines(words, T, scene_starts=[0.0, 14.0])
    assert [(l.voice, l.text, l.doubtful) for l in lines] == [
        ("V01", "Tu viens ?", False), ("V02", "Oui.", False),
        ("V01", "Bien. On y va.", True),      # l'écart de 3 s après « On » ne coupe pas : « On » ne finit pas une phrase
        ("V01", "Allez.", False)]             # écart de 1,3 s seulement : c'est la nouvelle scène à 14,0 qui coupe
    assert (lines[2].start, lines[2].end) == (8.5, 12.9)
    assert build_lines([], T, [0.0]) == []
```

- [ ] **Step 2–5 :** échec, code, vert, commit `feat(theatre): des mots aux répliques`.

---

### Task 8 : Distribution des rôles

**Files:** Create `src/cnews_tts/theatre/casting.py` · Test `tests/theatre/test_casting.py`

**Interfaces:**
- Consumes : `Line`, `format_clock`.
- Produces :
  - `DROP = "-"`
  - `VoiceStat(voice: str, seconds: float, count: int)` ; `voice_stats(lines: list[Line]) -> list[VoiceStat]` (temps de parole décroissant)
  - `pick_samples(lines: list[Line], voice: str, n: int = 4, min_s: float = 2.0, max_s: float = 12.0) -> list[Line]` — les plus longues répliques non douteuses de la voix dans `[min_s, max_s]`, rendues dans l'ordre du temps ; s'il n'y en a pas assez, compléter par les plus longues restantes
  - `cut_wav(src: Path, start: float, end: float, out: Path) -> None` — module `wave` ; heures relatives au début du wav, bornées à sa durée
  - `write_casting_template(path: Path, stats: list[VoiceStat]) -> bool` — `False` et rien d'écrit si le fichier existe
  - `class CastingError(ValueError)` ; `load_casting(path: Path, voices: set[str]) -> dict[str, str]` — une entrée par voix de `voices` ; valeur `""` si la voix manque dans le fichier ; valeurs débarrassées de leurs espaces de bord
  - `Sample(line: Line, wav: str, jpg: str)` (noms relatifs à la page) ; `write_casting_page(path: Path, stats: list[VoiceStat], samples: dict[str, list[Sample]]) -> None`

**Fichier `distribution.toml` (texte exact de l'en-tête) :**

```toml
# Distribution des rôles. Ouvrez distribution.html pour écouter et voir chaque voix.
# - Un nom par voix, entre guillemets : V01 = "MARIE"
# - Le même nom pour deux voix les fusionne.
# - "-" écarte la voix (télévision dans le décor, chanson, voix off).
# - "" laisse la voix sous son numéro dans le script, à régler plus tard.
[voix]
V01 = ""    # 12 min 30 s, 214 répliques
```

Durée dans le commentaire : `20 s` en dessous d'une minute, sinon `12 min 30 s`.

**Page `distribution.html` :** autonome (styles en ligne, pas de script, pas de réseau), une section par voix dans l'ordre de `stats`, avec numéro, temps de parole, nombre de répliques, puis pour chaque extrait un lecteur `<audio controls src=…>`, l'image et le texte précédé de son heure `HH:MM:SS`. En tête de page, cet avertissement : « L'image montre parfois celui qui écoute, pas celui qui parle : fiez-vous d'abord à la voix. »

- [ ] **Step 1 : Tests**

```python
L = [Line(0, 5, "V02", "Un."), Line(5, 8, "V01", "Deux <b> & trois."), Line(8, 20, "V01", "Quatre."),
     Line(20, 21, "V01", "Cinq.", True), Line(30, 34, "V01", "Six.")]

def test_stats_and_samples():
    assert voice_stats(L) == [VoiceStat("V01", 20.0, 4), VoiceStat("V02", 5.0, 1)]
    assert [l.text for l in pick_samples(L, "V01", n=2)] == ["Quatre.", "Six."]
    assert [l.text for l in pick_samples(L, "V02", n=4)] == ["Un."]

def test_template_never_overwritten_and_load(tmp_path):
    p = tmp_path / "distribution.toml"
    assert write_casting_template(p, voice_stats(L)) is True
    assert 'V01 = ""    # 20 s, 4 répliques' in p.read_text(encoding="utf-8")
    p.write_text('[voix]\nV01 = " MARIE "\n', encoding="utf-8")
    assert write_casting_template(p, voice_stats(L)) is False
    assert load_casting(p, {"V01", "V02"}) == {"V01": "MARIE", "V02": ""}

def test_load_errors(tmp_path):
    p = tmp_path / "d.toml"
    p.write_text('[voix]\nV99 = "X"\n', encoding="utf-8")
    with pytest.raises(CastingError, match="V99"):
        load_casting(p, {"V01"})
    p.write_text('[voix]\nV01 = MARIE\n', encoding="utf-8")
    with pytest.raises(CastingError, match="guillemets"):       # message qui rappelle la forme attendue
        load_casting(p, {"V01"})
    p.write_text('[voix]\nV01 = 3\n', encoding="utf-8")
    with pytest.raises(CastingError, match="V01"):
        load_casting(p, {"V01"})

def test_cut_wav_and_page(tmp_path):
    src = sine_wav(tmp_path / "a.wav", seconds=10)
    cut_wav(src, 2.0, 99.0, tmp_path / "c.wav")
    with wave.open(str(tmp_path / "c.wav")) as f:
        assert abs(f.getnframes() / 16000 - 8.0) < 0.01
    write_casting_page(tmp_path / "d.html", voice_stats(L), {"V01": [Sample(L[1], "distribution/V01-1.wav", "distribution/V01-1.jpg")]})
    html = (tmp_path / "d.html").read_text(encoding="utf-8")
    assert "Deux &lt;b&gt; &amp; trois." in html and 'src="distribution/V01-1.wav"' in html
    assert "00:00:05" in html and html.index("V01") < html.index("V02") and "celui qui écoute" in html
```

- [ ] **Step 2–5 :** échec, code, vert, commit `feat(theatre): distribution des rôles`.

---

### Task 9 : Le fichier du script

**Files:** Create `src/cnews_tts/theatre/playscript.py` · Test `tests/theatre/test_playscript.py`

**Interfaces:**
- Consumes : `Line`, `Scene`, `format_clock`, `parse_clock`, `DROP`.
- Produces :
  - `Speech(name: str, text: str, cue: str = "", voices: tuple[str, ...] = (), doubtful: bool = False)`
  - `Direction(text: str)`
  - `SceneBlock(start: float | None = None, present: str = "", items: list[Speech | Direction] = <liste vide>)`
  - `Act(scenes: list[SceneBlock], implicit: bool = False)`
  - `Play(title: str = "", subtitle: str = "", creation: str = "", dedication: str = "", characters: list[tuple[str, str]] = <liste vide>, place: str = "", acts: list[Act] = <liste vide>)` — listes par `field(default_factory=list)`
  - `class ScriptError(ValueError)` avec `.line: int` ; message `"ligne 12 : …"`
  - `format_play(play: Play) -> str`, `parse_play(text: str) -> Play`
  - `build_play(lines: list[Line], scenes: list[Scene], casting: dict[str, str], title: str) -> Play`

**Syntaxe de `script.txt`** — un paragraphe par ligne, lignes vides ignorées à la lecture :

```
TITRE: Épisode 1
SOUS-TITRE:
CREATION:
DEDICACE:

== PERSONNAGES ==
MARIE, mère de famille
LIEU: La scène est dans une maison de campagne.

== ACTE ==

== SCENE == [00:12:31]
PRESENTS: Marie, Paul, puis Léa
(( La cuisine, le soir. Une table mise pour quatre. ))

MARIE: Ils ont dit sept heures. {V03}
PAUL (sans lever les yeux): Ils ont dit « vers » sept heures. {V01+V07 ?}
V09: Je reste pas longtemps. {V09}
```

- Les quatre lignes d'en-tête sont toujours écrites, dans cet ordre ; à la lecture elles sont facultatives et ne sont admises qu'avant la première ligne `==`.
- `== ACTE ==` ne porte pas de numéro : actes et scènes sont numérotés à l'impression. Sans aucune ligne `== ACTE ==`, toutes les scènes vont dans un acte `implicit=True`, que `format_play` n'écrit pas.
- `== SCENE ==` peut porter `[HH:MM:SS]` (repère), ou rien.
- Didascalie : ligne qui commence par `((` et finit par `))`.
- Réplique : `NOM: texte`, `NOM (jeu): texte`, suivie ou non du repère `{V03}`, `{V01+V07}`, `{V03 ?}` (le `?` = douteux) ou `{?}`. Le nom va jusqu'au premier `: ` ou à la première ` (` ; il ne contient ni `:` ni `(`. Seule une accolade **en fin de ligne** et de cette forme est un repère ; toute autre accolade appartient au texte.
- Mots réservés en position de nom : `TITRE`, `SOUS-TITRE`, `CREATION`, `DEDICACE`, `PRESENTS`, `LIEU`.
- Dans `== PERSONNAGES ==` : `NOM, présentation` (ou `NOM` seul) et `LIEU: …`.
- Erreurs (`ScriptError` avec la ligne) : ligne non reconnue ; réplique, didascalie ou `PRESENTS` hors d'une scène ; `== … ==` inconnu ; heure illisible ; seconde ligne `PRESENTS` dans une scène.
- `format_play` : en-tête sous la forme `CLE: valeur`, ou `CLE:` sans espace quand la valeur est vide ; section `== PERSONNAGES ==` écrite seulement s'il y a des personnages ou un lieu ; une ligne vide avant chaque ligne `==` ; l'en-tête d'une scène est sa ligne `== SCENE ==`, sa ligne `PRESENTS` si elle n'est pas vide, et son premier élément si c'est une didascalie ; une ligne vide le sépare des éléments suivants s'il y en a ; le fichier finit par un saut de ligne.

**`build_play` :** écarte les répliques dont la voix vaut `DROP` ; nom = valeur de la distribution, ou le numéro de voix si elle est vide ; une réplique appartient à la scène provisoire qui contient son début ; deux répliques consécutives de même nom dans la même scène sont fusionnées (textes joints par une espace, `voices` cumulées sans doublon, `doubtful` si l'une l'est) ; les scènes sans réplique sont gardées, vides ; un seul acte implicite ; `characters` = les noms dans l'ordre de première apparition, sans présentation ; `title` rempli, le reste vide.

- [ ] **Step 1 : Tests**

```python
SAMPLE = '''TITRE: Épisode 1
SOUS-TITRE:
CREATION:
DEDICACE:

== PERSONNAGES ==
MARIE, mère de famille
LE JUGE
LIEU: La scène est dans une maison.

== ACTE ==

== SCENE == [00:12:31]
PRESENTS: Marie, puis le juge
(( La cuisine, le soir. ))

MARIE: Ils ont dit : sept heures (au plus tard). {V03}
LE JUGE (sans lever les yeux): Une accolade {ici} reste du texte. {V01+V07 ?}
(( Il sort. ))
MARIE: Ajoutée à la main.

== SCENE ==
'''

def test_roundtrip_and_model():
    play = parse_play(SAMPLE)
    assert format_play(play) == SAMPLE
    scene = play.acts[0].scenes[0]
    assert (play.title, play.place, play.characters) == (
        "Épisode 1", "La scène est dans une maison.", [("MARIE", "mère de famille"), ("LE JUGE", "")])
    assert scene.start == 751.0 and scene.present == "Marie, puis le juge"
    assert scene.items[1] == Speech("MARIE", "Ils ont dit : sept heures (au plus tard).", voices=("V03",))
    assert scene.items[2] == Speech("LE JUGE", "Une accolade {ici} reste du texte.", "sans lever les yeux", ("V01", "V07"), True)
    assert scene.items[4] == Speech("MARIE", "Ajoutée à la main.")
    assert play.acts[0].scenes[1] == SceneBlock() and not play.acts[0].implicit

def test_no_act_line_means_implicit_act():
    text = "TITRE: X\nSOUS-TITRE:\nCREATION:\nDEDICACE:\n\n== SCENE == [00:00:00]\n\nA: Oui. {V01}\n"
    play = parse_play(text)
    assert play.acts[0].implicit and format_play(play) == text

@pytest.mark.parametrize("bad,line", [
    ("== SCENE ==\nune ligne sans nom\n", 2), ("MARIE: hors scène\n", 1), ("== SCÈNE ==\n", 1),
    ("== SCENE == [12h31]\n", 1), ("== SCENE ==\nPRESENTS: A\nPRESENTS: B\n", 3), ("== SCENE ==\nTITRE: trop tard\n", 2)])
def test_errors_name_the_line(bad, line):
    with pytest.raises(ScriptError, match=f"ligne {line} ") as e:
        parse_play(bad)
    assert e.value.line == line

def test_build_play():
    lines = [Line(1, 2, "V01", "Un."), Line(2, 3, "V03", "Deux.", True), Line(3, 4, "V02", "Bruit."),
             Line(4, 5, "V04", "Trois."), Line(61, 62, "V01", "Quatre.")]
    scenes = [Scene(1, 0, 60), Scene(2, 60, 90), Scene(3, 90, 120)]
    play = build_play(lines, scenes, {"V01": "MARIE", "V03": "MARIE", "V02": "-", "V04": ""}, title="Épisode 1")
    s1, s2, s3 = play.acts[0].scenes
    assert s1.items == [Speech("MARIE", "Un. Deux.", voices=("V01", "V03"), doubtful=True), Speech("V04", "Trois.", voices=("V04",))]
    assert s2.items == [Speech("MARIE", "Quatre.", voices=("V01",))] and (s2.start, s3.items) == (60.0, [])
    assert play.characters == [("MARIE", ""), ("V04", "")] and play.acts[0].implicit
    assert parse_play(format_play(play)) == play
    assert build_play(lines, scenes, {v: "-" for v in ("V01", "V02", "V03", "V04")}, "X").characters == []
```

(La fusion se fait après le retrait des voix écartées : « Bruit. » disparaît sans laisser de trace.)

- [ ] **Step 2–5 :** échec, code, vert, commit `feat(theatre): fichier du script, lecture et écriture`.

---

### Task 10 : Typographie, texte balisé, épreuve

**Files:** Create `src/cnews_tts/theatre/typo.py`, `src/cnews_tts/theatre/proof.py` · Test `tests/theatre/test_typo.py`, `tests/theatre/test_proof.py`

**Interfaces:**
- Consumes : `Play`, `Act`, `SceneBlock`, `Speech`, `Direction`, `format_clock`.
- Produces :
  - `french_typo(text: str) -> str`
  - `act_title(n: int) -> str` — `1 → "ACTE PREMIER"`, `2 → "ACTE II"`, puis chiffres romains
  - `layout_text(play: Play) -> str` — le texte balisé `mise-en-page.txt`
  - `proof_html(play: Play) -> str` — l'épreuve

**Typographie (`NBSP` = U+00A0, `NNBSP` = U+202F) :** `'` → `’` ; `"…"` droits → `« … »` ; `NBSP` après `«` et avant `»` ; `NNBSP` avant `;` `!` `?` ; `NBSP` avant `:` ; une espace ordinaire déjà présente à ces endroits est remplacée, une absente est ajoutée ; `...` → `…` ; ` - ` → ` — ` ; un `:` entre deux chiffres (`12:30`) est laissé tel quel ; idempotente.

**Texte balisé :** une ligne par paragraphe, `@@BALISE@@ ` puis le texte passé par `french_typo`. Balises, dans l'ordre d'apparition : `TITRE`, `SOUSTITRE`, `CREATION`, `DEDICACE` (omises si vides) ; `PERSOTITRE` (texte `PERSONNAGES`) ; `PERSO` (nom entouré de `⟦` `⟧`, puis `, présentation`) ; `LIEU` ; puis par acte `ACTE` (`act_title`, omis si l'acte est implicite), par scène `SCENE` (`Scène 1`, numérotation reprise à 1 à chaque acte), `PRESENTS` (omis si vide), et par élément `DIDA`, ou `NOM` suivi de `REP`. Dans `REP`, une indication de jeu précède le texte sous la forme `⟦(sans lever les yeux)⟧ `. Les caractères `⟦`, `⟧` et la suite `@@` sont retirés des textes avant balisage. Une scène sans élément est omise, et ne consomme pas de numéro.

**Épreuve :** page HTML autonome, lisible à l'écran et imprimable ; même numérotation ; dans la marge de chaque scène son heure, et de chaque réplique ses voix d'origine et, si elle est douteuse, une marque visible (fond ou filet coloré + le mot « douteux ») ; les noms encore de la forme `V07` sont mis en évidence ; texte passé par `french_typo` et échappé.

- [ ] **Step 1 : Tests**

```python
def test_french_typo():
    assert french_typo('Il a dit "non" : pourquoi ? Bon...') == "Il a dit «\u00a0non\u00a0»\u00a0: pourquoi\u202f? Bon…"
    assert french_typo("J'arrive! Attends;non - si.") == "J’arrive\u202f! Attends\u202f;non — si."
    assert french_typo("« Déjà » : ok ?") == "«\u00a0Déjà\u00a0»\u00a0: ok\u202f?"
    assert french_typo("à 12:30") == "à 12:30"
    once = french_typo('"Oui" ? Non !')
    assert french_typo(once) == once

def test_act_title():
    assert [act_title(n) for n in (1, 2, 4, 9)] == ["ACTE PREMIER", "ACTE II", "ACTE IV", "ACTE IX"]

PLAY = Play(title="Épisode 1", characters=[("MARIE", "mère de famille"), ("PAUL", "")], place="La scène est à la campagne.",
            acts=[Act([SceneBlock(751.0, "Marie, Paul", [Direction("La cuisine."), Speech("MARIE", "Déjà ?", voices=("V03",)),
                                                         Speech("PAUL", "Oui @@ ⟦ <b>.", "bas", ("V01",), True)]),
                       SceneBlock(800.0)]),
                  Act([SceneBlock(900.0, "", [Speech("V07", "Bon.", voices=("V07",))])])])

def test_layout_text():
    assert layout_text(PLAY).splitlines() == [
        "@@TITRE@@ Épisode 1", "@@PERSOTITRE@@ PERSONNAGES", "@@PERSO@@ ⟦MARIE⟧, mère de famille", "@@PERSO@@ ⟦PAUL⟧",
        "@@LIEU@@ La scène est à la campagne.",
        "@@ACTE@@ ACTE PREMIER", "@@SCENE@@ Scène 1", "@@PRESENTS@@ Marie, Paul", "@@DIDA@@ La cuisine.",
        "@@NOM@@ MARIE", "@@REP@@ Déjà\u202f?", "@@NOM@@ PAUL", "@@REP@@ ⟦(bas)⟧ Oui   <b>.",
        "@@ACTE@@ ACTE II", "@@SCENE@@ Scène 1", "@@NOM@@ V07", "@@REP@@ Bon."]

def test_proof_html():
    html = proof_html(PLAY)
    assert "&lt;b&gt;" in html and "00:12:31" in html and "V01" in html and "douteux" in html
    assert html.count("Scène 1") == 2 and "ACTE II" in html
```

(Dans `REP` de Paul : `@@` et `⟦` retirés laissent leurs espaces voisines telles quelles.)

- [ ] **Step 2–5 :** échec, code, vert, commit `feat(theatre): typographie, texte balisé et épreuve`.

---

### Task 11 : La commande `theatre`

**Files:**
- Create: `src/cnews_tts/theatre/prepare.py`, `src/cnews_tts/theatre/cli.py`
- Modify: `src/cnews_tts/__main__.py`, `README.md`
- Test: `tests/theatre/test_prepare.py`, `tests/theatre/test_cli.py`

**Interfaces:**
- Consumes : tout ce qui précède.
- Produces :
  - `run_prepare(cfg: Config, video: Path, track: int | None = None, start: float | None = None, end: float | None = None, min_voices: int | None = None, max_voices: int | None = None, redo: bool = False, model=None, diarizer=None, out: Callable[[str], None] = print) -> int`
  - `cli.add_parser(sub, common) -> None` ; `cli.run(args, cfg: Config) -> int`
  - Ligne de commande :
    - `theatre prepare <video> [--piste N] [--debut HH:MM:SS] [--fin HH:MM:SS] [--voix-min N] [--voix-max N] [--refaire]`
    - `theatre script <nom> [--force]`
    - `theatre epreuve <nom>`
  - Codes de retour : `0` fait ; `2` une action de l'utilisateur est attendue (message affiché) ; `1` erreur.

**`run_prepare`, dans l'ordre**, chaque étape annoncée par `out` et sautée si son fichier existe (sauf `redo`) :
1. Vidéo introuvable → message, `1`. Pistes son : aucune → message, `1` ; plusieurs et `track is None` → `out` liste `N — langue — titre` pour chacune et la ligne « Relancez avec --piste N », `2`.
2. `prepare.json` = `{video, track, start, end}`. S'il existe avec d'autres valeurs et `not redo` → message qui nomme ce qui diffère et propose `--refaire`, `2`. Avec `redo` : supprimer tous les résultats calculés du dossier **sauf** `distribution.toml` et `script.txt`.
3. `audio.wav` (`extract_audio`).
4. `mots.json` : `model or load_model(cfg)`, `transcribe_words(..., offset=start or 0)`, progression en pourcentage ; puis libérer le modèle s'il a été chargé ici.
5. `tours.json` : `(diarizer or diarize)(audio, token=os.environ.get("HF_TOKEN", ""), min_speakers=…, max_speakers=…)`, `number_voices(..., offset)`. Une `RuntimeError` (jeton manquant) → son message, `2` ; `mots.json` est déjà écrit, la relance ne retranscrit pas.
6. `coupes.json`, `scenes.json` (`detect_cuts`, `provisional_scenes` avec les réglages `cfg.theatre`).
7. `repliques.json` (`build_lines`).
8. Planches : `render_scene` pour chaque scène dont le dossier n'a pas de `planche.jpg`.
9. Distribution : extraits (`pick_samples`, `cut_wav`, `extract_frame` au milieu de la réplique), `write_casting_page`, `write_casting_template`.
10. Copier les fichiers de `theatre/consignes/` dans le dossier (`CONSIGNES-didascalies.md`, `CONSIGNES-mise-en-page.md`, `maquette.html`), en les remplaçant.
11. Résumé : durée traitée, nombre de mots, de segments écartés, de répliques dont douteuses, de voix, de scènes ; puis « Ouvrez `<chemin>\distribution.html`, remplissez `distribution.toml`, puis lancez : `python -m cnews_tts theatre script <nom>` ». Sans aucun mot : le dire clairement, écrire quand même les fichiers, `0`.

**`theatre script`** : `script.txt` existe et pas `--force` → message, `2`. Sinon `load_casting` (erreur → message, `1`), `build_play` (titre = nom du dossier), `format_play`, écriture ; puis lister les voix restées sans nom et la commande suivante (ouvrir une session et suivre `CONSIGNES-didascalies.md`).

**`theatre epreuve`** : `parse_play` (erreur → `script.txt, ligne N : …`, `1`) ; écrit `epreuve.html` et `mise-en-page.txt` ; affiche le nombre d'actes, de scènes, de répliques, de répliques douteuses et de noms encore de la forme `V07`.

- [ ] **Step 1 : Tests** — dans `tests/theatre/conftest.py` : `make_video` (tâche 3) ; `FakeModel(segments)` et `FakeDiarizer(turns)`, qui notent leurs appels dans `.calls` ; `SEGS`, deux segments de mots inventés entre 0 et 30 s du wav ; `cfg` avec `data_dir` et `voices_dir` sous `tmp_path` (donc `cfg.theatre_dir` aussi) ; `config_file`, une copie de `config.toml` dont `[paths] data_dir` pointe sous `tmp_path` ; `prepared`, le `Workdir` d'un dossier préparé par `run_prepare` avec ces faux, distribution remplie

```python
def test_prepare_end_to_end_then_cached(cfg, tmp_path):
    video = make_video(tmp_path, seconds=30, audio_tracks=1)
    model, diar = FakeModel(SEGS), FakeDiarizer([(0.0, 15.0, "A"), (15.0, 30.0, "B")])
    assert run_prepare(cfg, video, model=model, diarizer=diar, out=lambda s: None) == 0
    w = Workdir.for_video(cfg.theatre_dir, video)
    for p in (w.audio, w.words, w.turns, w.scenes, w.lines, w.casting_html, w.casting_toml,
              w.scene_dir(1) / "planche.jpg", w.root / "CONSIGNES-didascalies.md", w.root / "maquette.html"):
        assert p.exists(), p
    w.casting_toml.write_text('[voix]\nV01 = "MARIE"\n', encoding="utf-8")
    assert run_prepare(cfg, video, model=model, diarizer=diar, out=lambda s: None) == 0
    assert (len(model.calls), len(diar.calls)) == (1, 1)                 # rien recalculé
    assert "MARIE" in w.casting_toml.read_text(encoding="utf-8")         # jamais écrasé

def test_prepare_asks_for_the_track(cfg, tmp_path):
    said, video = [], make_video(tmp_path, seconds=4, audio_tracks=2)
    assert run_prepare(cfg, video, model=FakeModel([]), out=said.append) == 2
    assert any("--piste" in s for s in said) and not Workdir.for_video(cfg.theatre_dir, video).audio.exists()

def test_prepare_missing_token_keeps_the_words(cfg, tmp_path):
    def no_token(*a, **k):
        raise RuntimeError("Jeton Hugging Face manquant")
    video, model, said = make_video(tmp_path, seconds=30, audio_tracks=1), FakeModel(SEGS), []
    assert run_prepare(cfg, video, model=model, diarizer=no_token, out=said.append) == 2
    assert any("Jeton" in s for s in said)
    assert run_prepare(cfg, video, model=model, diarizer=FakeDiarizer([(0.0, 30.0, "A")]), out=lambda s: None) == 0
    assert len(model.calls) == 1

def test_prepare_refuses_changed_range_without_redo(cfg, tmp_path):
    video = make_video(tmp_path, seconds=30, audio_tracks=1)
    args = dict(model=FakeModel(SEGS), diarizer=FakeDiarizer([(0.0, 30.0, "A")]), out=lambda s: None)
    assert run_prepare(cfg, video, **args) == 0
    said = []
    assert run_prepare(cfg, video, start=10.0, **{**args, "out": said.append}) == 2
    assert any("--refaire" in s for s in said)
    w = Workdir.for_video(cfg.theatre_dir, video)
    w.script.write_text("à garder", encoding="utf-8")
    assert run_prepare(cfg, video, start=10.0, redo=True, **args) == 0
    assert w.script.read_text(encoding="utf-8") == "à garder"
    assert all(word.start >= 10.0 for word in load_json(w.words, Word))

def test_prepare_without_any_word_and_without_video(cfg, tmp_path):
    video = make_video(tmp_path, seconds=10, audio_tracks=1)
    assert run_prepare(cfg, video, model=FakeModel([]), diarizer=FakeDiarizer([]), out=lambda s: None) == 0
    assert run_prepare(cfg, tmp_path / "absent.mp4", out=lambda s: None) == 1

def test_cli_script_and_epreuve(config_file, prepared):       # dossier préparé par run_prepare, distribution remplie
    assert main(["--config", str(config_file), "theatre", "script", prepared.root.name]) == 0
    assert main(["--config", str(config_file), "theatre", "script", prepared.root.name]) == 2      # refuse d'écraser
    assert main(["--config", str(config_file), "theatre", "script", prepared.root.name, "--force"]) == 0
    assert main(["--config", str(config_file), "theatre", "epreuve", prepared.root.name]) == 0
    assert prepared.proof_html.exists() and prepared.layout_txt.read_text(encoding="utf-8").startswith("@@TITRE@@ ")
    prepared.script.write_text("== SCENE ==\nn'importe quoi\n", encoding="utf-8")
    assert main(["--config", str(config_file), "theatre", "epreuve", prepared.root.name]) == 1

def test_cli_times_and_unknown_name(config_file, capsys):
    with pytest.raises(SystemExit):
        main(["--config", str(config_file), "theatre", "prepare", "x.mp4", "--debut", "1h02"])
    assert main(["--config", str(config_file), "theatre", "script", "inconnu"]) == 1
```

- [ ] **Step 2 :** échec. **Step 3 :** code ; dans `__main__.py`, `cli.add_parser(sub, common)` et `elif args.command == "theatre": return cli.run(args, cfg)` avec journal `theatre.log` dans `cfg.theatre_dir / "logs"`. **Step 4 :** `pytest -q` entièrement vert.
- [ ] **Step 5 : README** : section « Un épisode en script de théâtre » — installation (`pip install -e ".[dev,theatre]"`), création du compte et du jeton Hugging Face et `HF_TOKEN` (étapes exactes relevées à la tâche 1), installation de la police EB Garamond, les six étapes avec leurs commandes, le tableau des réglages `[theatre]`, et le paragraphe « Ce qu'il faut attendre » de la spec.
- [ ] **Step 6 :** commit `feat(theatre): commandes prepare, script et epreuve`.

---

### Task 12 : Consignes de la séance de didascalies

**Files:**
- Create: `src/cnews_tts/theatre/consignes/didascalies.md`, `src/cnews_tts/theatre/consignes/maquette.html` (copie de `.superpowers/brainstorm/767-1796238410/content/mise-en-page.html`, rendue autonome : `<!DOCTYPE html>`, `<meta charset>`, sans les attributs `onclick` / `data-choice`)
- Create (provisoire, complété à la tâche 13) : `src/cnews_tts/theatre/consignes/mise-en-page.md`
- Test: `tests/theatre/test_consignes.py`

**Interfaces:**
- Consumes : la syntaxe de `script.txt` (tâche 9), les noms de fichiers du dossier de travail, la commande `theatre epreuve`.

Le fichier s'adresse à une IA qui ne sait rien du projet. Il suit, dans cet ordre, la liste « Ce que les consignes doivent contenir » de la spec, point par point, et y ajoute :
- **la syntaxe complète de `script.txt`**, avec l'exemple de la tâche 9, et la règle : les repères `{V03}` et `[HH:MM:SS]` se conservent tels quels ; une réplique coupée en deux garde son repère sur les deux moitiés ; une réplique réattribuée garde son repère de voix d'origine ;
- **comment retrouver les images** : la scène `[00:12:31]` a sa planche dans le dossier `scenes/S…` dont l'heure de début correspond (table dans `scenes.json`) ; après fusion de deux scènes, regarder les deux planches ;
- **comment poser des actes** : insérer des lignes `== ACTE ==` ; ne jamais numéroter ;
- **les fichiers que la séance tient** : `avancement-didascalies.md` (scènes faites, noms donnés aux lieux, décisions sur les personnages) et `doutes.md` (une ligne par doute, précédée de l'heure) ;
- **le rythme** : traiter les scènes par lots d'une dizaine, enregistrer `script.txt` et l'avancement après chaque lot, lancer `theatre epreuve` après chaque lot pour vérifier la syntaxe ;
- **trois exemples** de didascalie bonne / mauvaise (la mauvaise parle de caméra, invente un sentiment, ou plaisante).

- [ ] **Step 1 : Test**

```python
def test_consignes_are_packaged_and_complete():
    folder = files("cnews_tts.theatre") / "consignes"
    text = (folder / "didascalies.md").read_text(encoding="utf-8")
    for needed in ("== ACTE ==", "== SCENE ==", "PRESENTS:", "((", "{V03}", "scenes.json", "avancement-didascalies.md",
                   "doutes.md", "theatre epreuve", "3 à 5 actes", "ponctuation", "caméra"):
        assert needed in text, needed
    assert "<!DOCTYPE html>" in (folder / "maquette.html").read_text(encoding="utf-8")
    assert (folder / "mise-en-page.md").is_file()
```

- [ ] **Step 2–4 :** échec, rédaction, vert. **Step 5 : relecture à froid** : relire `didascalies.md` seul, du début à la fin, en se demandant à chaque étape « avec ce seul fichier et le dossier de travail, est-ce que je saurais quoi faire, et où écrire ? » ; combler chaque manque. **Step 6 :** commit `docs(theatre): consignes de la séance de didascalies`.

---

### Task 13 : Essai de bout en bout et consignes de mise en page

Tâche de vérification réelle. **Demande à l'utilisateur** un fichier vidéo (l'épisode, ou n'importe quelle fiction en français pour l'essai) et le MCP de DesignCraft branché.

**Files:** Modify `src/cnews_tts/theatre/consignes/mise-en-page.md`, `tests/theatre/test_consignes.py`, `config.toml` (seuils), `README.md` si l'essai change un conseil.

- [ ] **Step 1 : Extrait de 10 minutes.** `theatre prepare <video> --debut 00:05:00 --fin 00:15:00`. Relever : durée de calcul de chaque étape, mémoire vidéo maximale, nombre de voix, de scènes, de répliques douteuses.
- [ ] **Step 2 : Juger à l'œil et à l'oreille**, sur `distribution.html` et dix répliques prises au hasard : les voix sont-elles séparées de façon utilisable ? Y a-t-il des phrases inventées sur la musique ? Les scènes provisoires sont-elles trop longues (plusieurs décors dans une planche) ? Régler `[theatre]` et `--voix-min/--voix-max` en conséquence ; noter les valeurs retenues dans `config.toml`. Si les scènes sont inutilisables, ajouter le regroupement par ressemblance d'image (voir « Écarts assumés ») dans une tâche à part.
- [ ] **Step 3 :** remplir `distribution.toml`, `theatre script`, puis faire soi-même la séance de didascalies sur l'extrait en suivant `CONSIGNES-didascalies.md` à la lettre, sans rien utiliser de ce qu'on sait par ailleurs. Corriger les consignes partout où il a fallu deviner.
- [ ] **Step 4 :** `theatre epreuve`, relire `epreuve.html`.
- [ ] **Step 5 : DesignCraft, sur `mise-en-page.txt` de l'extrait.** Document A4 à pages en vis-à-vis désactivées, marges 72 pt, bloc de texte principal ; styles de la maquette ; `file.place` avec `autoflow` ; un `find.change` (`grep: true`) par balise, `^@@NOM@@ (.+)$` → `$1` avec `paraStyle`, et `⟦([^⟧]+)⟧` → `$1` avec `charStyle` (dans un `batch`, `$1` s'écrit `$$1`). Vérifier et noter, par des rendus de pages (`render_page`) :
  1. le numéro de page automatique centré « — 7 — » posé sur la page type, absent de la page de titre ;
  2. qu'un nom de personnage n'est jamais seul en bas de page (chercher une page où le cas se présente ; essayer les attributs de paragraphe de maintien avec le suivant) ;
  3. le saut de page avant chaque `ACTE`, et la page de titre et la page « Personnages » seules sur leur page ;
  4. qu'aucune police n'est manquante (`font.list`) ;
  5. le temps de composition, extrapolé à l'épisode entier.
  Si l'un des points 1 à 3 est impossible dans DesignCraft, **s'arrêter et en parler à l'utilisateur** (spec).
- [ ] **Step 6 : Écrire `mise-en-page.md`** d'après ce qui a marché : contenu demandé par la spec (« second fichier de consignes »), la table balise → style avec les valeurs de style retenues, les commandes DesignCraft dans l'ordre, le fichier `avancement-mise-en-page.md`, l'enregistrement du document dans le dossier de travail et l'export `file.exportPdf`, la liste finale des retouches à faire à la main. Étendre le test de la tâche 12 : `mise-en-page.md` contient `@@NOM@@`, `find.change`, `autoflow`, `font.list`, `file.exportPdf`, `maquette.html`.
- [ ] **Step 7 :** comparer une page composée à `maquette.html` côte à côte ; montrer le rendu à l'utilisateur.
- [ ] **Step 8 :** `pytest -q` vert ; commit `docs(theatre): consignes de mise en page, réglages issus de l'essai réel`.
- [ ] **Step 9 :** rendre la main à l'utilisateur avec : les durées mesurées, ce qu'il doit attendre sur l'épisode entier, et la suite des commandes à lancer.
