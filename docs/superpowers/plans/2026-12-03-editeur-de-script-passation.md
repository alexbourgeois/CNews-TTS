# Passation — construction de l'éditeur de script.txt

Pour l'agent qui construit l'éditeur. Ce document dit où en est le projet, ce qu'il faut lire, comment travailler
avec l'utilisateur et quels pièges ont déjà coûté du temps. Il ne remplace ni la conception ni le plan : il les
introduit.

## 1. À lire, dans cet ordre

1. [La conception de l'éditeur](../specs/2026-12-03-editeur-de-script-design.md) : ce que l'utilisateur veut, et
   la section « Mes choix » (décisions de l'agent précédent, acceptées par l'utilisateur).
2. [Le plan de construction](2026-12-03-editeur-de-script.md) : six tâches, tests compris, avec les noms, les
   signatures, les routes et la forme exacte de l'état JSON.
3. Pour le contexte : [la conception du script de théâtre](../specs/2026-12-02-script-de-theatre-design.md)
   (sections « Le fichier du script » et « Ce qu'il faut attendre ») et les § 3 et § 7 de
   `src/cnews_tts/theatre/consignes/didascalies.md` (règles des repères `{V01}`, qui s'appliquent aussi à
   l'éditeur).
4. Le code sur lequel tout s'appuie : `src/cnews_tts/theatre/playscript.py` (modèle `Play`, `parse_play`,
   `format_play`), `model.py`, `workdir.py`, `proof.py`, `cli.py`, et `src/cnews_tts/game.py` (exemple de serveur
   `http.server` déjà dans le projet).
5. La maquette validée par l'utilisateur : `.superpowers/brainstorm/68-1796290247/content/editeur.html` (fichier
   local, non versionné ; l'ouvrir dans un navigateur, l'image de droite est `image.jpg` dans le même dossier).

S'il existe `graphify-out/` à la racine, la consigne globale de l'utilisateur demande de l'interroger d'abord ;
sinon, lire les fichiers ci-dessus suffit.

## 2. L'utilisateur

- Francophone ; **lui parler simplement**, en français, sans jargon : pas de connaissances de développeur à supposer.
  Messages du programme en français simple.
- Relit les épreuves et corrige ; préfère voir le résultat (rendus, captures) plutôt que des explications.
- Préférences permanentes (fichier `CLAUDE.md` global de l'utilisateur), qui **priment sur les compétences** :
  - modèle des sous-agents : conception, plans et revues de code sur `opus` ; code mécanique (1-2 fichiers, spec
    complète) sur `haiku` ; autre code et débogage sur `sonnet` ; un correctif bloqué aux rondes 4-5 sur `opus` ;
    **toujours préciser `model`** en lançant un sous-agent ;
  - quand une compétence nomme `superpowers:brainstorming`, `writing-plans`, `requesting-code-review`,
    `test-driven-development`, `executing-plans` ou `subagent-driven-development`, prendre la **version
    personnelle** du même nom (`~/.claude/skills/`).
- Pour le plan précédent, l'utilisateur avait demandé une exécution **sans sous-agent**. Pour celui-ci, le choix n'est pas encore
  fait (c'est la seule question à lui poser au démarrage) : **lui demander** s'il préfère l'exécution par sous-agents (une tâche et une revue chacun) ou dans une
  seule session (une revue à la fin).
- **Jamais de push, de fusion de branche ni de publication sans son accord explicite.**

## 3. L'état du dépôt

- Branche **`theatre`**, non fusionnée dans `main` : elle porte toute la commande `theatre` (prepare, script,
  epreuve), les consignes des deux séances d'IA, et les documents de l'éditeur. **Décidé par l'utilisateur le
  2026-12-03** : pas de fusion pour l'instant, et l'éditeur se construit **sur cette même branche `theatre`** (pas
  de nouvelle branche, pas de worktree). Ne pas reposer la question ; à la fin, demander seulement s'il veut
  fusionner maintenant.
- 165 tests passent : `./.venv/Scripts/python -m pytest -q` (environ 30 s).
- **`test.aac` à la racine** est un fichier de l'utilisateur, non suivi : ne jamais le lire, le modifier ni
  l'ajouter. Ajouter les fichiers un par un (`git add <fichiers>`), jamais `git add -A` ni `git add .`.
- Commits en français, un par tâche, terminés par `Co-Authored-By: <modèle> <noreply@anthropic.com>`.

## 4. L'environnement

- Windows 11, PowerShell et Git Bash ; Python 3.12 dans `.venv` (`.\.venv\Scripts\python`). ffmpeg et ffprobe sont
  dans le PATH. Edge : `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`.
- Lancer une commande du projet : `.\.venv\Scripts\python -m cnews_tts theatre <sous-commande> …`. Depuis Git Bash,
  préfixer `PYTHONIOENCODING=utf-8` pour l'affichage des accents.
- Les données sont sous `data/` (ignoré par git). Le dossier d'essai de l'éditeur :
  `data/theatre/Famille.d.accueil.S01E01.Telle.mere.telle.fille.FRENCH.1080p.WEB.H264-BTT/` — un extrait de 10 min
  (5:00 à 15:00) d'un épisode de 52 min. Son `prepare.json` donne le chemin de la vidéo :
  `data/famille_accueil/Famille.d.accueil.S01E01.Telle.mere.telle.fille.FRENCH.1080p.WEB.H264-BTT.mkv` (3,4 Go,
  H.264 + AAC dans un `.mkv`, avec sous-titres et images jointes).
- **Le `script.txt` de ce dossier est un vrai travail** (séance de didascalies faite, 3 actes, 9 scènes, 91
  répliques) : le copier ailleurs avant l'essai réel et le remettre ensuite (tâche 6). Il contient aussi
  `doutes.md` et `avancement-didascalies.md`, à ne pas toucher.
- Aucun extrait de l'épisode (texte, image, son) ne va dans le dépôt : les tests utilisent du texte inventé et la
  petite vidéo de mire de `tests/theatre/conftest.py` (`make_video`).

## 5. Pièges déjà rencontrés

- **Lignes de 120 caractères au plus** dans le code et les tests. `awk length` compte les octets (les accents
  comptent double) : mesurer en caractères avec Python.
- **Console Windows en cp1252** : un caractère comme « → » a déjà fait planter une commande. Tout affichage de la
  commande `theatre` passe par `_out` de `cli.py`, qui remplace l'inaffichable par « ? ». En faire autant dans
  `run_editor`.
- `format_play` réécrit tout le fichier dans une forme normalisée (lignes vides, ordre de l'en-tête) : c'est
  attendu ; seul le contenu doit être identique. `parse_play(format_play(p))` doit redonner la même pièce.
- Un repère `{…}` en fin de ligne est lu comme repère de voix : d'où le refus, dans le plan, d'un texte de
  réplique qui finirait par `{V03}`.
- `ScriptError` (fichier mal formé) porte le numéro de ligne : l'afficher tel quel, comme `theatre epreuve`.
- Les heures sont toujours en secondes depuis le **début du fichier vidéo**, même pour un extrait traité avec
  `--debut`.
- Le serveur de compagnon visuel de la conception (`.superpowers/brainstorm/…`) n'a rien à voir avec l'éditeur ;
  ne pas s'en servir comme base.

## 6. Ce qui reste ouvert, hors de ce plan

Défauts mineurs relevés à la revue de la branche `theatre`, volontairement non corrigés (l'utilisateur décidera) :

- une réplique ou didascalie vide laisse une balise `@@REP@@` non remplacée dans DesignCraft ;
- un nom de distribution contenant « ( » est relu comme une indication de jeu ;
- une réplique écrite sous `== PERSONNAGES ==` devient un personnage sans message ;
- `--piste` négatif n'est pas refusé avec un message clair ;
- sans l'extra `theatre` installé, `prepare` s'arrête sur une trace Python.

L'éditeur refuse déjà les textes vides (plan, tâche 1), ce qui évite le premier cas pour ce qui passe par lui.

## 7. À la fin

Rendre la main à l'utilisateur en français simple avec : ce qui marche (en le lui montrant si possible : capture
de l'éditeur dans Edge), les écarts de temps mesurés à l'essai réel, si la vidéo `.mkv` a été lue directement ou
copiée en MP4, la commande à lancer (`theatre editer <nom>`), les choix faits en cours de route, et la question
de la fusion de la branche.
