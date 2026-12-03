# Éditeur de script.txt avec la vidéo — plan de construction

> **Pour les agents :** SOUS-COMPÉTENCE REQUISE : superpowers:subagent-driven-development (recommandé) ou
> superpowers:executing-plans, tâche par tâche. Les étapes sont des cases à cocher (`- [ ]`).

**But :** une commande `theatre editer <nom>` qui ouvre dans le navigateur la pièce mise en forme à gauche et la
vidéo à droite, et qui enregistre dans `script.txt` chaque correction (texte, personnage, coupe, fusion,
didascalies, présents, scènes, actes, personnages).

**Architecture :** trois modules Python sans dépendance nouvelle, testés avec pytest — `editing.py` (opérations
pures sur l'objet `Play` déjà défini dans `playscript.py`), `timing.py` (heure de chaque réplique, retrouvée dans
`mots.json`), `editor.py` (serveur `http.server` local : page, état de la pièce en JSON, opérations, vidéo par
plages d'octets) — et une page unique `editor_page.html` (HTML + JavaScript sans bibliothèque). Après chaque
opération, le serveur enregistre `script.txt` et renvoie tout l'état ; la page se redessine. Pas d'état côté page
qui puisse diverger du fichier.

**Technologies :** Python 3.12, bibliothèque standard (`http.server`, `difflib`, `json`, `webbrowser`,
`subprocess` pour ffmpeg), pytest ; navigateur Chrome ou Edge.

**Conception :** [docs/superpowers/specs/2026-12-03-editeur-de-script-design.md](../specs/2026-12-03-editeur-de-script-design.md)
(à lire en entier avant la tâche 1), qui s'appuie sur
[2026-12-02-script-de-theatre-design.md](../specs/2026-12-02-script-de-theatre-design.md) et sur les règles de
repères de `src/cnews_tts/theatre/consignes/didascalies.md` (§ 3 et § 7).

## Contraintes globales

- Lignes de code et de test : 120 caractères au plus (`.venv` ; vérifier les lignes ajoutées).
- Messages pour l'utilisateur en français simple ; noms de code en anglais, docstrings et commentaires en français,
  comme le reste du module `theatre`.
- Aucune dépendance nouvelle ; rien ne part sur Internet ; le serveur écoute sur `127.0.0.1` seulement.
- `script.txt` est écrit par `write_text_atomic` (de `cnews_tts.theatre.model`) avec `format_play`, et doit
  toujours relire sans erreur par `parse_play`.
- Repères de voix : coupe → les deux moitiés gardent `voices` et `doubtful` ; fusion → voix réunies sans doublon,
  dans l'ordre (première réplique puis seconde), `doubtful` = l'un ou l'autre ; changement de personnage → `voices`
  inchangées.
- Copie `script.txt.avant-edition` faite à chaque ouverture de l'éditeur (état avant cette séance d'édition).
- Tests sur du texte inventé ; aucun extrait de l'épisode dans le dépôt (`data/` est ignoré par git).
- Ne jamais toucher `test.aac` (fichier de l'utilisateur à la racine, non suivi) ; jamais de `git add -A`.
- Commandes : tests `./.venv/Scripts/python -m pytest -q` ; un fichier :
  `./.venv/Scripts/python -m pytest -q tests/theatre/test_editing.py`.
- Messages de commit en français, terminés par la ligne
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` (ou le modèle qui écrit) ; pas de push sans accord.

## Revue : points de vigilance

1. **Texte tapé qui casse la syntaxe** : retour à la ligne collé, texte qui finit par `{V03}`, nom contenant `:` ou
   `(`, didascalie contenant `))` en fin → l'enregistrement relit à l'identique, ou l'opération est refusée avec un
   message (`EditError`) et le fichier n'est pas touché. → `test_typed_text_survives_save` (tâche 1).
2. **Référence périmée** (indices hors limites, réplique attendue mais didascalie trouvée) → `EditError`, fichier
   inchangé, jamais de trace Python dans la page. → `test_stale_reference_is_refused` (tâche 1) et
   `test_bad_operation_answers_400_and_keeps_file` (tâche 4).
3. **Vidéo de 3 Go et déplacements rapides** : plages `bytes=N-`, `bytes=N-M`, plage hors fichier (416), navigateur
   qui coupe la connexion en pleine lecture (le serveur continue). → `test_video_ranges` et
   `test_client_disconnect_does_not_kill_server` (tâche 4).
4. **Vidéo absente ou illisible** : l'éditeur s'ouvre, le panneau vidéo le dit ; la copie MP4 de repli échoue
   proprement si ffmpeg échoue. → `test_state_without_video` (tâche 4).
5. **Noms des présents** : « Marie », « la mère de Romane », « puis le garçon et la petite fille », nom inconnu →
   reconnus sans tenir compte des majuscules, nouveaux noms en capitales. → `test_menu_names_from_presents`
   (tâche 1).

---

## Structure des fichiers

```
src/cnews_tts/theatre/
  editing.py        références, opérations sur la pièce, menus de personnages, EditError
  timing.py         heure de chaque réplique (alignement sur mots.json)
  editor.py         serveur local : page, /api/piece, /api/op, /api/remux, /video ; run_editor()
  editor_page.html  la page (HTML, CSS, JavaScript)
  proof.py          _numbered devient numbered (public), utilisé aussi par editor.py
  workdir.py        + script_backup, video_copy
  cli.py            + sous-commande « editer »
pyproject.toml      package-data : + "theatre/*.html"
README.md           + étape « relire et corriger dans l'éditeur »
tests/theatre/
  test_editing.py, test_timing.py, test_editor.py ; test_cli.py, test_workdir.py complétés
```

**Références.** Une réplique ou une didascalie se désigne par `Ref = tuple[int, int, int]` : (indice de l'acte
dans `play.acts`, indice de la scène dans `act.scenes`, indice de l'élément dans `scene.items`), tous à partir
de 0. Une scène par `(acte, scène)`. Les indices changent après une opération : la page relit tout l'état après
chacune.

**Position.** Plusieurs opérations agissent « ici » : `(ref, offset)`, `offset` = nombre de caractères du texte de
la réplique avant le point cliqué. Règle commune (fonction `_cut_point`, tâche 2) : réplique et
`0 < offset < len(texte)` → la réplique est coupée en deux (même personnage) et la position est entre les deux
moitiés ; `offset == 0`, ou didascalie → juste avant l'élément ; `offset >= len(texte)` → juste après.

---

### Tâche 1 : opérations sur les répliques et menus de personnages

**Fichiers :**
- Créer : `src/cnews_tts/theatre/editing.py`
- Tests : `tests/theatre/test_editing.py`

**Interfaces :**
- Utilise : `Play`, `Act`, `SceneBlock`, `Speech`, `Direction`, `parse_play`, `format_play` de `playscript.py`.
- Produit :
  - `Ref = tuple[int, int, int]` ; `class EditError(ValueError)` (message en français pour l'utilisateur) ;
  - `speech_at(play: Play, ref: Ref) -> Speech` et `item_at(play, ref) -> Speech | Direction` (EditError si
    l'indice n'existe pas ou si l'élément n'est pas du bon type) ;
  - `set_text(play, ref, text: str) -> None` — texte d'une réplique ;
  - `set_speaker(play, ref, name: str) -> None` ;
  - `split_speech(play, ref, offset: int, name: str) -> bool` — False et rien de changé si une moitié serait vide ;
  - `can_merge(play, ref) -> bool` ; `merge_with_previous(play, ref) -> None` ;
  - `presents_names(present: str, known: list[str]) -> list[str]` ;
  - `menu_names(play, act: int, scene: int) -> tuple[list[str], list[str]]` — (présents, autres).

Règles (de la conception) :
- Texte et noms nettoyés : retours à la ligne et tabulations → une espace, espaces de bord retirées.
- `set_text` ne change ni `voices` ni `doubtful` (une réplique corrigée reste douteuse). Il refuse (EditError) un texte vide (« pour retirer une réplique, réunissez-la à la précédente avec
  Supprimer ») et un texte qui finirait par un repère `{V03}` / `{?}` (« un texte ne peut pas finir par {…} »).
- `set_speaker` / `split_speech` refusent un nom vide ou contenant `:` ou `(`.
- `split_speech` : la première moitié garde l'indication de jeu (`cue`) ; la seconde n'en a pas ; les deux gardent
  `voices` et `doubtful`.
- `can_merge` : vrai seulement si l'élément juste au-dessus, dans la même scène, est une réplique.
  `merge_with_previous` lève EditError sinon (« rien à réunir au-dessus : première réplique de la scène ou
  didascalie juste avant »). Texte réuni : `a.text + " " + ("(" + b.cue + ") " si b.cue) + b.text` ; nom et `cue`
  de la première.
- `presents_names` : découper aux virgules, puis aux mots « puis » et « et » isolés ; chaque morceau nettoyé,
  vide écarté ; un morceau égal (sans tenir compte des majuscules, `casefold`) à un nom de `known` prend ce nom ;
  sinon il est mis en capitales (`upper()`). Ordre gardé, sans doublon.
- `menu_names` : `known` = noms de `play.characters` puis noms des répliques de toute la pièce, dans cet ordre,
  sans doublon ; présents = `presents_names(scene.present, known)` ; autres = `known` moins les présents.

- [ ] **Étape 1 : tests**

```python
SCRIPT = """TITRE: Essai
SOUS-TITRE:
CREATION:
DEDICACE:

== PERSONNAGES ==
MARIE, mère
LA MÈRE DE LÉA
LIEU: Une maison.

== SCENE == [00:00:10]
PRESENTS: Marie, puis la mère de Léa et le facteur
(( La cuisine. ))

MARIE (bas): Tu viens ? Non. {V01}
PAUL: Oui. {V02 ?}
LÉA: Bon. {V03}
(( Elle sort. ))
PAUL: Encore. {V02}
"""

def play():
    return parse_play(SCRIPT)

def test_split_keeps_markers_and_cue():
    p = play()
    assert split_speech(p, (0, 0, 1), len("Tu viens ?"), "PAUL")
    a, b = p.acts[0].scenes[0].items[1:3]
    assert (a.name, a.text, a.cue, a.voices) == ("MARIE", "Tu viens ?", "bas", ("V01",))
    assert (b.name, b.text, b.cue, b.voices) == ("PAUL", "Non.", "", ("V01",))
    assert not split_speech(p, (0, 0, 1), 0, "PAUL")              # moitié vide : rien ne change

def test_merge_joins_markers_and_doubt():
    p = play()
    merge_with_previous(p, (0, 0, 2))
    m = p.acts[0].scenes[0].items[1]
    assert (m.name, m.text, m.voices, m.doubtful) == ("MARIE", "Tu viens ? Non. Oui.", ("V01", "V02"), True)

def test_merge_keeps_second_cue_in_text():
    p = parse_play(SCRIPT.replace("PAUL: Oui.", "PAUL (fort): Oui."))
    merge_with_previous(p, (0, 0, 2))
    assert p.acts[0].scenes[0].items[1].text == "Tu viens ? Non. (fort) Oui."

def test_merge_refused_after_a_direction_or_first_speech():
    p = play()
    assert not can_merge(p, (0, 0, 1)) and not can_merge(p, (0, 0, 5)) and can_merge(p, (0, 0, 3))
    with pytest.raises(EditError):
        merge_with_previous(p, (0, 0, 5))

def test_speaker_change_keeps_voices():
    p = play()
    set_speaker(p, (0, 0, 2), "LÉA")
    assert p.acts[0].scenes[0].items[2].voices == ("V02",)

def test_typed_text_survives_save():                          # point de vigilance 1
    p = play()
    set_text(p, (0, 0, 2), "Ligne\ncollée : (oui) a: b ))")
    assert speech_at(parse_play(format_play(p)), (0, 0, 2)).text == "Ligne collée : (oui) a: b ))"
    for bad in ("", "  ", "fini {V03}", "fini {?}"):
        with pytest.raises(EditError):
            set_text(p, (0, 0, 2), bad)
    for bad in ("A:B", "A (B)", ""):
        with pytest.raises(EditError):
            set_speaker(p, (0, 0, 2), bad)

def test_stale_reference_is_refused():                        # point de vigilance 2
    p = play()
    for ref in ((0, 0, 99), (0, 5, 0), (3, 0, 0), (0, 0, 0)):  # (0, 0, 0) est une didascalie
        with pytest.raises(EditError):
            set_text(p, ref, "x")

def test_menu_names_from_presents():                          # point de vigilance 5
    assert presents_names("Marie, puis la mère de Léa et le facteur", ["MARIE", "LA MÈRE DE LÉA"]) == [
        "MARIE", "LA MÈRE DE LÉA", "LE FACTEUR"]
    assert menu_names(play(), 0, 0) == (["MARIE", "LA MÈRE DE LÉA", "LE FACTEUR"], ["PAUL", "LÉA"])
```

- [ ] **Étape 2 :** lancer `test_editing.py` — attendu : échec à l'import (`editing` n'existe pas).
- [ ] **Étape 3 :** écrire `editing.py` (signatures et règles ci-dessus). `Speech` est figé (`frozen`) : remplacer
  l'élément par `dataclasses.replace(...)`.
- [ ] **Étape 4 :** relancer — attendu : tout passe ; puis la suite complète, verte.
- [ ] **Étape 5 :** commit `feat(theatre): éditeur — opérations sur les répliques et menus de personnages`.

### Tâche 2 : didascalies, scènes, actes, en-tête et personnages

**Fichiers :**
- Modifier : `src/cnews_tts/theatre/editing.py`
- Tests : `tests/theatre/test_editing.py`

**Interfaces :**
- Utilise : tâche 1.
- Produit :
  - `insert_direction(play, ref, offset: int, text: str) -> Ref` — renvoie la référence de la didascalie créée ;
  - `set_direction(play, ref, text: str) -> None` (texte vide refusé : supprimer plutôt) ;
    `delete_direction(play, ref) -> None` ;
  - `new_scene(play, ref, offset: int, start: float | None) -> tuple[int, int]` — renvoie (acte, scène) créée ;
  - `delete_scene(play, act: int, scene: int) -> None` ;
  - `set_presents(play, act: int, scene: int, text: str) -> None` (vide permis) ;
  - `new_act(play, ref, offset: int, start: float | None) -> int` — renvoie l'indice de l'acte créé ;
    `delete_act(play, act: int) -> None` ;
  - `set_header(play, field: str, text: str) -> None`, `field` ∈ `title`, `subtitle`, `creation`, `dedication`,
    `place` (autre valeur : EditError) ;
  - `set_characters(play, text: str) -> None` — une ligne par rôle, `NOM, présentation` ou `NOM`, lignes vides
    ignorées.

Règles :
- `_cut_point(play, ref, offset) -> int` (privée) : position dans `scene.items` selon la règle « Position » du haut
  du plan ; coupe la réplique en deux (même nom) si besoin, en passant par `split_speech`.
- `new_scene` : les éléments de la scène à partir du point de coupe passent dans une nouvelle `SceneBlock(start)`
  insérée juste après, dans le même acte ; présents vides. Couper au tout début d'une scène : EditError (« la scène
  commence déjà ici »).
- `delete_scene` : refusé (EditError) pour la toute première scène de la pièce. Sinon ses éléments rejoignent la
  fin de la scène d'avant (la dernière de l'acte d'avant si c'est la première de son acte), précédés, si la scène
  avait des présents, d'une didascalie portant le texte des présents ; sa didascalie d'ouverture reste une
  didascalie. Un acte devenu vide disparaît.
- `new_act` : le point de coupe ouvre une nouvelle scène si ce n'est pas déjà un début de scène (via `new_scene`) ;
  cette scène et les suivantes de l'acte passent dans un nouvel `Act` inséré après. Si l'acte d'origine était
  `implicit`, il devient explicite (`implicit=False`), pour que la pièce ait deux actes numérotés.
- `delete_act` : refusé pour le premier acte ; ses scènes rejoignent l'acte d'avant.
- Les textes sont nettoyés comme en tâche 1 ; une didascalie ne peut pas commencer par `((` ni finir par `))`
  (EditError), les présents ne peuvent pas contenir de retour à la ligne (nettoyés).

- [ ] **Étape 1 : tests** (même `SCRIPT` que la tâche 1)

```python
def test_insert_direction_in_the_middle_splits_the_speech():
    p = play()
    ref = insert_direction(p, (0, 0, 1), len("Tu viens ?"), "Un temps.")
    items = p.acts[0].scenes[0].items
    assert ref == (0, 0, 2) and items[2] == Direction("Un temps.")
    assert (items[1].text, items[3].text, items[3].name, items[3].voices) == ("Tu viens ?", "Non.", "MARIE", ("V01",))

def test_new_and_deleted_scene_lose_nothing():
    p = play()
    assert new_scene(p, (0, 0, 3), 0, 12.0) == (0, 1)
    scenes = p.acts[0].scenes
    assert [type(i).__name__ for i in scenes[1].items] == ["Speech", "Direction", "Speech"]
    assert scenes[1].start == 12.0 and scenes[1].present == ""
    set_presents(p, 0, 1, "Léa")
    delete_scene(p, 0, 1)
    assert [getattr(i, "text") for i in p.acts[0].scenes[0].items][-4:] == ["Léa", "Bon.", "Elle sort.", "Encore."]
    with pytest.raises(EditError):
        delete_scene(p, 0, 0)

def test_new_act_makes_the_first_act_explicit():
    p = play()
    assert new_act(p, (0, 0, 3), 0, 12.0) == 1
    assert [a.implicit for a in p.acts] == [False, False] and len(p.acts[1].scenes) == 1
    text = format_play(p)
    assert text.count("== ACTE ==") == 2 and parse_play(text).acts[1].scenes[0].start == 12.0
    delete_act(p, 1)
    assert len(p.acts) == 1 and len(p.acts[0].scenes) == 2

def test_header_and_characters():
    p = play()
    set_header(p, "title", "La Famille")
    set_characters(p, "MARIE, mère\n\nPAUL\n")
    assert p.title == "La Famille" and p.characters == [("MARIE", "mère"), ("PAUL", "")]
    with pytest.raises(EditError):
        set_header(p, "auteur", "x")

def test_every_operation_rereads():                          # le fichier reste lisible
    p = play()
    insert_direction(p, (0, 0, 2), 99, "Il rit.")
    new_scene(p, (0, 0, 4), 0, None)
    assert format_play(parse_play(format_play(p))) == format_play(p)
```

- [ ] **Étape 2 :** lancer — attendu : échec (fonctions absentes).
- [ ] **Étape 3 :** écrire les fonctions dans `editing.py`.
- [ ] **Étape 4 :** relancer — tout passe ; suite complète verte.
- [ ] **Étape 5 :** commit `feat(theatre): éditeur — didascalies, scènes, actes et personnages`.

### Tâche 3 : l'heure de chaque réplique

**Fichiers :**
- Créer : `src/cnews_tts/theatre/timing.py`
- Tests : `tests/theatre/test_timing.py`

**Interfaces :**
- Utilise : `Play`, `Speech` (playscript), `Word` (model), `Ref` (editing).
- Produit : `speech_times(play: Play, words: list[Word]) -> dict[Ref, float]` — une entrée pour **chaque**
  réplique de la pièce, en secondes depuis le début de la vidéo.

Méthode (choix du plan) : normaliser en suites de jetons (minuscules `casefold`, lettres et chiffres seulement,
apostrophes et ponctuation retirées ; `"c'est"` → `["c", "est"]`) d'une part tous les mots de `mots.json`, d'autre
part le texte de toutes les répliques bout à bout en retenant pour chaque jeton sa réplique ;
`difflib.SequenceMatcher(None, jetons_répliques, jetons_mots, autojunk=False).get_matching_blocks()`. L'heure d'une
réplique = `start` du mot apparié à son **premier jeton apparié**. Sans aucun jeton apparié : la fin (`end`) du
dernier mot apparié de la réplique précédente ; sinon le repère `start` de sa scène ; sinon `0.0`.

- [ ] **Étape 1 : tests**

```python
def words(text, start=100.0, step=0.5):                       # un mot toutes les 0,5 s
    return [Word(start + step * k, start + step * k + 0.4, " " + t) for k, t in enumerate(text.split())]

W = words("Tu viens ce soir ? Non, j'ai pas le temps. Dommage, on dîne tôt.")

def script(*lines):
    return parse_play("TITRE:\nSOUS-TITRE:\nCREATION:\nDEDICACE:\n== SCENE == [00:01:40]\n" + "\n".join(lines))

def test_untouched_and_split_lines():
    p = script("MARIE: Tu viens ce soir ? {V01}", "PAUL: Non, j'ai pas le temps. {V02}", "PAUL: Dommage, {V02}",
               "MARIE: on dîne tôt. {V02}")
    assert speech_times(p, W) == {(0, 0, 0): 100.0, (0, 0, 1): 102.5, (0, 0, 2): 105.0, (0, 0, 3): 105.5}

def test_corrected_and_handwritten_lines():
    p = script("MARIE: Tu viens ce soir ? {V01}", "PAUL: Absolument pas. {V02}",
               "PAUL: Bah, j'ai pas le temps. {V02}")
    t = speech_times(p, W)
    assert t[(0, 0, 1)] == pytest.approx(101.9)                # rien d'apparié : fin de « soir », mot d'avant
    assert t[(0, 0, 2)] == 103.0                               # premier mot qui correspond encore : « j'ai »

def test_no_words_falls_back_to_scene_start():
    assert speech_times(script("MARIE: Bonjour."), []) == {(0, 0, 0): 100.0}
```

  (Dans `test_corrected_and_handwritten_lines`, « ? » ne donne pas de jeton : le dernier mot apparié de la réplique
  d'avant est « soir », qui finit à 101,9 s.)

- [ ] **Étape 2 :** lancer — échec à l'import.
- [ ] **Étape 3 :** écrire `timing.py`.
- [ ] **Étape 4 :** relancer — tout passe ; suite complète verte.
- [ ] **Étape 5 :** commit `feat(theatre): éditeur — heure de chaque réplique`.

### Tâche 4 : le serveur de l'éditeur

**Fichiers :**
- Créer : `src/cnews_tts/theatre/editor.py`
- Modifier : `src/cnews_tts/theatre/workdir.py` (+ `script_backup = root / "script.txt.avant-edition"`,
  `video_copy = root / "video.mp4"`), `src/cnews_tts/theatre/proof.py` (`_numbered` → `numbered`, les deux appels
  suivent)
- Tests : `tests/theatre/test_editor.py`, `tests/theatre/test_workdir.py`

**Interfaces :**
- Utilise : tâches 1 à 3 ; `numbered` (proof) ; `Workdir` ; `load_json`, `Word`, `write_text_atomic` (model).
- Produit :
  - `class EditorSession` : `__init__(self, workdir: Workdir, video: Path | None)` — lit `script.txt` (ScriptError
    remontée telle quelle), `mots.json` (absent : liste vide), écrit la copie `script_backup`, calcule les heures ;
    `state(self) -> dict` ; `apply(self, op: dict) -> dict` (applique, enregistre `script.txt`, recalcule les
    heures, renvoie `state()` ; EditError remontée) ; `video_path(self) -> Path | None` (la copie MP4 si elle
    existe, sinon la vidéo d'origine si elle existe, sinon None) ; `remux(self) -> None` (RuntimeError avec la fin
    du message de ffmpeg en cas d'échec) ;
  - `start_editor(session: EditorSession, port: int = 0) -> ThreadingHTTPServer` (lancé dans un fil, comme
    `game.start_server`) ;
  - `run_editor(session, port: int = 0, open_browser: bool = True, out=print) -> int` — affiche l'adresse, ouvre le
    navigateur, sert jusqu'à `Ctrl` + `C`, puis rappelle de lancer `theatre epreuve <nom>` ; renvoie 0.

**Routes** (toutes sur 127.0.0.1) :

| Route | Réponse |
|---|---|
| `GET /` | `editor_page.html` (lu dans le paquet, `importlib.resources`) |
| `GET /api/piece` | `state()` en JSON |
| `POST /api/op` | corps JSON = une opération ; 200 + nouvel état, ou 400 `{"error": message}` |
| `POST /api/remux` | lance `remux()` ; 200 + état, ou 500 `{"error": message}` |
| `GET /video` | la vidéo, avec `Accept-Ranges: bytes` ; `Range: bytes=N-` ou `bytes=N-M` → 206 + `Content-Range` ; plage hors fichier → 416 ; sans vidéo → 404 ; envoi par blocs de 1 Mio, `BrokenPipeError` / `ConnectionResetError` ignorées |

Types MIME : `.mp4` → `video/mp4`, `.mkv` → `video/x-matroska`, `.webm` → `video/webm`, sinon
`application/octet-stream`.

**Remux** : `ffmpeg -v error -y -i <vidéo> -map 0:v:0 -map 0:a:<piste> -c copy -movflags +faststart <tmp.mp4>`
puis renommage en `video.mp4` ; `<piste>` = `track` de `prepare.json` (0 par défaut).

**Opérations** (`op` et champs ; `ref` = liste de trois entiers) :

| `op` | champs | fonction (tâches 1-2) |
|---|---|---|
| `text` | `ref`, `text` | `set_text` |
| `speaker` | `ref`, `name` | `set_speaker` |
| `split` | `ref`, `offset`, `name` | `split_speech` |
| `merge` | `ref` | `merge_with_previous` |
| `direction_insert` | `ref`, `offset`, `text` | `insert_direction` |
| `direction_text` | `ref`, `text` | `set_direction` |
| `direction_delete` | `ref` | `delete_direction` |
| `scene_new` | `ref`, `offset` | `new_scene` avec `start=None`, puis, heures recalculées, `start` = heure de la première réplique de la nouvelle scène arrondie à la seconde inférieure (comme `build_play`) ; aucune réplique : None |
| `scene_delete` | `act`, `scene` | `delete_scene` |
| `presents` | `act`, `scene`, `text` | `set_presents` |
| `act_new` | `ref`, `offset` | `new_act` (même start que `scene_new`) |
| `act_delete` | `act` | `delete_act` |
| `header` | `field`, `text` | `set_header` |
| `characters` | `text` | `set_characters` |

Opération inconnue ou champ manquant : EditError. Une opération refusée ne touche pas au fichier.

**État** (`state()`), forme exacte :

```
{"name": "<nom du dossier>", "title", "subtitle", "creation", "dedication", "place",
 "characters": [[nom, présentation], …],
 "video": {"url": "/video" ou null, "path": "<chemin cherché>", "copy": true si la copie MP4 est servie},
 "acts": [{"title": "ACTE PREMIER" ou null, "scenes": [{"number": 1 ou null, "start": secondes ou null,
   "present": "…", "menu": {"present": […], "others": […]},
   "items": [{"kind": "speech", "name", "cue", "text", "doubtful", "time", "can_merge"} |
             {"kind": "direction", "text"}]}]}]}
```

`number` et `title` viennent de `numbered(play)` ; les indices dans les listes sont les références.

- [ ] **Étape 1 : tests** — dossier de travail fabriqué dans `tmp_path` (`script.txt` du `SCRIPT` de la tâche 1,
  `mots.json` de quelques `Word`, `prepare.json` `{"video": <chemin>, "track": 0}`, petite vidéo
  `make_video(tmp_path, seconds=3)` de `conftest`) ; serveur lancé par `start_editor(session, port=0)`, requêtes
  par `urllib.request`.
  - `test_page_and_state` : `GET /` contient `id="texte"` et `id="video"` ; `GET /api/piece` →
    `acts[0]["scenes"][0]["menu"]["present"] == ["MARIE", "LA MÈRE DE LÉA", "LE FACTEUR"]` et un `time` sur chaque
    réplique.
  - `test_op_saves_script_and_backup` : `POST /api/op` `{"op": "speaker", "ref": [0, 0, 2], "name": "LÉA"}` →
    200 ; `script.txt` contient `LÉA: Oui. {V02 ?}` ; `script.txt.avant-edition` contient `PAUL: Oui. {V02 ?}`.
  - `test_bad_operation_answers_400_and_keeps_file` (vigilance 2) : `{"op": "merge", "ref": [0, 0, 1]}`,
    `{"op": "nope"}`, `{"op": "text", "ref": [9, 9, 9], "text": "x"}` → 400 avec `error` ; `script.txt` inchangé
    octet pour octet.
  - `test_video_ranges` (vigilance 3) : `Range: bytes=0-99` → 206, 100 octets, `Content-Range: bytes 0-99/<taille>` ;
    `bytes=100-` → le reste ; `bytes=<taille>-` → 416.
  - `test_client_disconnect_does_not_kill_server` (vigilance 3) : ouvrir `/video` par une socket brute, lire 10
    octets, fermer ; puis `GET /api/piece` → 200.
  - `test_state_without_video` (vigilance 4) : vidéo de `prepare.json` absente → `state()["video"]["url"] is None`,
    `"path"` = le chemin cherché ; `GET /video` → 404.
  - `test_remux_copies_to_mp4` : `remux()` crée `video.mp4` ; ensuite `video_path()` le renvoie et
    `state()["video"]["copy"]` est vrai.
  - `tests/theatre/test_workdir.py` : les deux nouveaux chemins.
- [ ] **Étape 2 :** lancer — échec à l'import.
- [ ] **Étape 3 :** écrire `editor.py`, compléter `workdir.py`, renommer `_numbered`.
- [ ] **Étape 4 :** relancer — tout passe ; suite complète verte.
- [ ] **Étape 5 :** commit `feat(theatre): éditeur — serveur local, opérations et vidéo`.

### Tâche 5 : la page et la commande `theatre editer`

**Fichiers :**
- Créer : `src/cnews_tts/theatre/editor_page.html`
- Modifier : `src/cnews_tts/theatre/cli.py`, `pyproject.toml` (`cnews_tts = ["*.html", "theatre/*.html",
  "theatre/consignes/*"]`), `README.md`
- Tests : `tests/theatre/test_cli.py`

**Interfaces :**
- Utilise : routes et forme de l'état de la tâche 4 ; `EditorSession`, `run_editor`.
- Produit : `theatre editer <nom> [--video FICHIER] [--port N]` (port 0 par défaut : le système en choisit un
  libre ; l'adresse est affichée).

**La page** (maquette : `.superpowers/brainstorm/68-1796290247/content/editeur.html`, à ouvrir) — deux colonnes,
texte à gauche (défilement propre), vidéo à droite (fixe). Elle relit l'état après chaque opération et redessine
tout, en remettant le curseur sur la même référence si elle existe encore.

- Mise en forme : titre et en-tête, page des personnages (un bloc éditable, une ligne par rôle), titres d'actes et
  de scènes numérotés (`title`, `number`), présents, didascalies en italique, nom centré au-dessus de chaque
  réplique (indication de jeu en italique à côté), texte dessous, filet rouge à gauche des répliques douteuses,
  réplique courante surlignée (orange de la maquette).
- Chaque texte (réplique, didascalie, présents, champs d'en-tête, personnages) est `contenteditable`, en texte
  brut (collage sans mise en forme). Il est envoyé quand on quitte le bloc ou après 800 ms sans frappe, s'il a
  changé ; indicateur « enregistré » / message d'erreur discret en haut. Une didascalie laissée vide à la sortie est
  supprimée (`direction_delete`).
- Clavier (attention : `preventDefault` seulement pour ces combinaisons) : `Ctrl`+`Espace` lecture/pause ;
  `Ctrl`+`←` / `Ctrl`+`→` −5 s / +5 s (bornées à la durée) ; `Tab` / `Maj`+`Tab` réplique suivante / précédente,
  la vidéo se place à son `time`, la réplique défile dans la vue ; flèches et frappe : comportement normal du
  navigateur ; `Échap` ferme un menu.
- Clic dans une réplique : curseur à l'endroit cliqué et vidéo placée à son `time`. Clic sur un titre de scène :
  vidéo à `start`.
- Clic sur un nom : menu — `menu.present`, filet, `menu.others` ; choisir → `speaker` ; bouton **Supprimer** →
  `merge`, grisé si `can_merge` est faux, avec une bulle (« rien à réunir au-dessus »).
- Clic droit dans une réplique (menu du navigateur remplacé) : position = décalage du curseur dans le texte
  (`document.caretPositionFromPoint` ou `caretRangeFromPoint`) ; menu : « Couper ici et donner la suite à… » (sous-
  menu des personnages, comme ci-dessus → `split`), « Insérer une didascalie ici » (→ `direction_insert` avec un
  texte vide puis curseur dedans ; texte envoyé à la sortie), « Nouvelle scène ici » (`scene_new`), « Nouvel acte
  ici » (`act_new`). Clic droit dans une didascalie : les trois derniers, la position étant « avant elle ».
- Clic sur un titre de scène ou d'acte : petit menu « Supprimer » (→ `scene_delete` / `act_delete`, grisé pour la
  première scène / le premier acte).
- Didascalie avec le curseur dedans : petit bouton « Supprimer » (→ `direction_delete`).
- Vidéo : `<video id="video" src="/video" preload="metadata">` sans contrôles du navigateur, heure courante /
  durée et barre de progression cliquable dessous, plus la ligne d'aide des touches de la maquette. Sans vidéo : le
  chemin cherché et l'option `--video`. Sur `error` de la vidéo (`MEDIA_ERR_SRC_NOT_SUPPORTED`) alors que
  `video.copy` est faux : message « Ce navigateur ne lit pas ce format : copie en MP4 en cours (environ une minute)… »,
  `POST /api/remux`, puis rechargement de la vidéo.

- [ ] **Étape 1 : tests** (`test_cli.py`)
  - `test_cli_editer_arguments` : l'analyse de `["theatre", "editer", "nom", "--video", "v.mkv", "--port", "0"]`
    donne `theatre_command == "editer"`, `video == Path("v.mkv")`, `port == 0`.
  - `test_cli_editer_runs_the_editor` : avec `prepared` (conftest) puis `theatre script`, et `run_editor`
    remplacé par un faux (monkeypatch dans `cnews_tts.theatre.editor`) qui note la session reçue et renvoie 0 :
    `main(["--config", …, "theatre", "editer", <nom>])` renvoie 0 et la session a lu le `script.txt` du dossier.
  - `test_cli_editer_without_script` : sans `script.txt` → code 1 et message « lancez d'abord « theatre script ».
  - `test_editor_page_is_packaged` : `files("cnews_tts.theatre") / "editor_page.html"` existe et contient
    `/api/op`, `/api/remux`, `contenteditable`, `caretPositionFromPoint`.
- [ ] **Étape 2 :** lancer — échec.
- [ ] **Étape 3 :** sous-commande `editer` dans `cli.py` (`ScriptError` → message `script.txt, ligne N : …` et
  code 1, comme `_proof`) ; écrire `editor_page.html` ; `pyproject.toml` ; README : dans la section du script de
  théâtre, une étape « Relire et corriger dans l'éditeur » (la commande, les gestes du tableau de la conception,
  « relancez `theatre epreuve` ensuite », la copie `script.txt.avant-edition`).
- [ ] **Étape 4 :** relancer — tout passe ; suite complète verte.
- [ ] **Étape 5 :** commit `feat(theatre): éditeur — page et commande theatre editer`.

### Tâche 6 : essai réel sur l'extrait

Sur le dossier `data/theatre/Famille.d.accueil.S01E01.Telle.mere.telle.fille.FRENCH.1080p.WEB.H264-BTT/` (script
déjà traité par la séance de didascalies), dans Edge. **Copier d'abord `script.txt` dans le dossier de travail
temporaire de la session** : c'est le travail de l'utilisateur.

- [ ] Lancer `.\.venv\Scripts\python -m cnews_tts theatre editer Famille.d.accueil.S01E01.Telle.mere.telle.fille.FRENCH.1080p.WEB.H264-BTT`.
- [ ] La vidéo `.mkv` se lit et se déplace ; sinon la copie MP4 se fait et se lit. Noter ce qui s'est passé et la
  durée de la copie.
- [ ] Dix répliques prises au hasard (dont deux coupées par la séance de didascalies) : écart entre la vidéo et
  l'heure de la réplique dans `repliques.json`, à noter ; attendu : une seconde au plus pour les non retouchées.
- [ ] Une coupe, une fusion, un changement de personnage, une didascalie insérée puis supprimée, une scène créée
  puis supprimée, un acte créé puis supprimé, une modification des présents (le menu suit) ; puis
  `theatre epreuve` sans erreur, et `script.txt` comparé à la copie : seules les modifications voulues.
- [ ] Remettre la copie de `script.txt` de l'utilisateur en place.
- [ ] Corriger ce que l'essai révèle (test d'abord quand c'est de la logique), suite verte, commit
  `fix(theatre): éditeur — réglages issus de l'essai réel` s'il y a lieu.
- [ ] Rendre la main à l'utilisateur : ce qui marche, les écarts mesurés, la commande.
