# Un épisode en script de théâtre — conception

Date : 2026-12-02

## Intention

À partir d'un fichier vidéo (mp4) d'une fiction télé, produire un **script de théâtre imprimé sur A4**, destiné à être **offert**. Le premier usage est le premier épisode de la série *Famille d'accueil*.

Le ressort du cadeau est le **décalage** : une série télé traitée avec tout le sérieux d'une édition de théâtre classique (actes, scènes, liste des personnages, didascalies en italique). L'objet imprimé compte autant que le texte : il doit se lire comme une vraie pièce, pas comme un relevé de transcription.

C'est un usage personnel : un exemplaire imprimé, rien n'est publié ni partagé par l'outil.

## Objectifs

1. **Les répliques, mot pour mot**, chacune attribuée au bon personnage.
2. **Les personnages nommés par l'utilisateur**, à l'oreille et à l'œil, sans qu'il ait à reconnaître un « LOCUTEUR 3 » dans le vide.
3. **Des didascalies** (lieu, moment, entrées et sorties, gestes marquants) écrites par une IA qui lit les répliques et regarde des images de l'épisode.
4. **Un découpage en actes et en scènes**, une page de titre et une page « Personnages ».
5. **Un fichier texte intermédiaire lisible**, que l'utilisateur corrige à la main avant l'impression.
6. **Une mise en page A4 « classique »**, choisie sur maquette, composée dans **DesignCraft** par une IA (via le MCP de DesignCraft) ; l'utilisateur retouche à la fin et imprime (voir « Mise en page »).
7. **Réutilisable** sur un autre mp4, sans rien changer au code.

## Non-objectifs

- Le direct : rien de tout cela ne touche `live`, `capture`, `transcribe`, `follow`.
- Trouver les vrais noms automatiquement (reconnaissance de visages, lecture du générique, déduction par le texte) : l'utilisateur nomme lui-même.
- Garder la mémoire des voix d'un épisode à l'autre.
- Réécrire le langage parlé en « beau français » : « je reste pas longtemps » reste tel quel, le contraste avec la mise en page fait partie du charme.
- Appeler une IA en ligne depuis la commande (pas de clé d'API) : les didascalies sont écrites dans une session Claude Code, voir « Séance de didascalies ».
- Exploiter une éventuelle piste de sous-titres du mp4. *(Choix de Claude : non demandé ; à reconsidérer seulement si la transcription s'avère trop mauvaise.)*
- Télécharger l'épisode : l'utilisateur fournit le fichier.
- Fabriquer le PDF final dans le projet : la mise en page se fait dans DesignCraft (décision de l'utilisateur). Le projet s'arrête au fichier du script relu, plus une épreuve de relecture.

## Anti-objectifs (échec même si « ça marche »)

- **Une réplique inventée dans le cadeau** : Whisper invente des phrases sur la musique et les silences, et une fiction en est pleine (générique, musique de fond). Ces phrases doivent être évitées (détection de parole) et filtrées (liste noire existante), et ce qui reste douteux doit être signalé au relecteur, pas imprimé en silence.
- **Une réplique réécrite par l'IA** : la séance de didascalies ne modifie jamais le texte d'une réplique, hors les retouches autorisées listées plus bas.
- **Des corrections manuelles écrasées** : aucune commande ne réécrit un fichier que l'utilisateur ou la séance a pu modifier (distribution, script) sans une demande explicite.
- **Des faits inventés dans les didascalies** : pas de geste, d'objet, de lien de parenté, de date de diffusion ou de nom d'acteur que ni les images ni les répliques ne montrent.
- **Un script qui se lit comme un scénario de tournage** : pas de « plan sur », « la caméra », « INT. CUISINE — SOIR ».

## Contraintes

- **Machine** : PC Windows 11 portable, NVIDIA RTX 3070 Laptop **8 Go** de mémoire vidéo, Python 3.12, `ffmpeg` / `ffprobe` dans le `PATH` (build de 2022).
- **Projet existant** : paquet `cnews_tts` (commandes dans `__main__.py`, réglages dans `config.toml`, modèle Whisper chargé par `transcribe.load_model`, filtre `hallucinations.is_hallucination`). La nouvelle fonctionnalité s'y ajoute comme une commande de plus, dans le même style (français, modules courts, logique pure testée avec pytest, modèles lourds injectables pour les tests).
- **Dépendances déjà là** : faster-whisper 1.2.1 (ctranslate2, `nvidia-cudnn-cu12` 9), onnxruntime. **PyTorch n'est pas installé.**
- **Durée** : un épisode long (de l'ordre d'une heure et demie ; à lire sur le fichier). La préparation peut prendre un bon moment, mais doit afficher sa progression.
- **Tout tourne sur la machine**, sauf la séance de didascalies et la séance de mise en page, qui passent par Claude Code.
- **Pas de date butoir** (confirmé par l'utilisateur) : on prend le temps de faire cohabiter proprement les dépendances, et les finitions ne sont pas à repousser.

## Le déroulé, vu par l'utilisateur

Six étapes. Chacune peut être relancée sans refaire les précédentes.

1. **Préparation** : une commande sur le mp4. Elle transcrit, sépare les voix, découpe en scènes provisoires, extrait des images et de courts extraits sonores. Tout va dans un dossier de travail.
2. **Distribution des rôles** : une page locale montre chaque voix ; l'utilisateur écrit les noms dans un petit fichier.
3. **Séance de didascalies** : l'utilisateur ouvre une session Claude Code et lui demande de suivre le fichier de consignes. L'IA écrit les actes, les scènes, les présents, les didascalies et la page des personnages.
4. **Relecture** : l'utilisateur corrige le fichier du script à la main.
5. **Mise en page** : l'utilisateur ouvre une session Claude Code avec le MCP de DesignCraft et lui demande de suivre les consignes de mise en page. L'IA compose toutes les pages ; l'utilisateur retouche à la fin.
6. **Impression** depuis DesignCraft.

Noms des commandes *(choix de Claude)* : une commande `theatre` avec trois sous-commandes, par exemple

```powershell
.\.venv\Scripts\python -m cnews_tts theatre prepare "D:\videos\episode1.mp4"
.\.venv\Scripts\python -m cnews_tts theatre script  episode1
.\.venv\Scripts\python -m cnews_tts theatre epreuve episode1
```

`prepare` fait l'étape 1 et fabrique la page de l'étape 2. `script` applique la distribution et écrit le fichier du script (à lancer après l'étape 2, avant l'étape 3). `epreuve` relit le fichier du script, signale les erreurs de syntaxe, et fabrique une **épreuve** : une page HTML simple, à lire à l'écran ou à imprimer pour relire, avec les repères (heures, répliques douteuses, voix d'origine) visibles dans la marge. Ce n'est pas l'objet final. Elle écrit aussi le script sous une **forme structurée** (actes, scènes, présents, didascalies, répliques, dans l'ordre), que la séance de mise en page lit sans avoir à connaître la syntaxe du fichier du script.

## Dossier de travail

`data/theatre/<nom>/`, où `<nom>` est le nom du fichier vidéo sans extension (`data/` est déjà ignoré par git). Il contient tout ce qu'il faut pour les étapes 2 à 5, y compris une copie des fichiers de consignes : une session Claude Code n'a besoin que de ce dossier.

Contenu attendu (les noms exacts sont laissés au constructeur) :

- l'audio extrait (mono 16 kHz) ;
- les mots horodatés de Whisper, avec les indices de confiance ;
- les tours de parole (qui parle de quand à quand), voix numérotées `V01`, `V02`… ;
- les répliques : texte, début, fin, voix ;
- les scènes provisoires et leurs images ;
- la page de distribution, ses images et ses extraits sonores ;
- le fichier de distribution (à remplir) ;
- le fichier du script (créé par `script`) ;
- les deux fichiers de consignes (didascalies, mise en page) et les fichiers d'avancement des séances ;
- l'épreuve et la forme structurée du script.

Les résultats coûteux (transcription, séparation des voix) sont gardés : relancer `prepare` ne les recalcule pas s'ils existent, sauf demande explicite.

## Étape 1 — Préparation

### Le fichier vidéo

L'utilisateur n'a pas encore le fichier : on ne sait pas si ce sera l'épisode seul ou un enregistrement télé brut (publicités, bout d'un autre programme, plusieurs pistes son). *Choix de Claude :* `prepare` s'en protège.

- **Piste son** : s'il y en a plusieurs, `prepare` les liste (langue, titre) et s'arrête en demandant laquelle prendre, plutôt que de travailler une heure sur une piste d'audiodescription. Une option permet de l'indiquer d'avance.
- **Début et fin** : deux options facultatives pour ne traiter qu'une partie du fichier. Elles servent aussi à l'essai sur un extrait court.
- **Les heures des repères comptent depuis le début du fichier**, extrait ou non : on retrouve ainsi un passage en ouvrant le mp4 dans un lecteur.

### Transcription

Whisper `large-v3` (réglage `transcribe.model` existant), en français, avec **l'heure de chaque mot** (`word_timestamps=True`) et la détection de parole. Les segments de la liste noire d'hallucinations sont écartés, comme dans `transcribe.py`.

Les segments à confiance faible (`avg_logprob` très bas, `compression_ratio` élevé, `no_speech_prob` élevé) ne sont pas supprimés : ils sont **marqués comme douteux** et le marquage suit la réplique jusqu'au fichier du script, pour le relecteur. *(Seuils : choix du constructeur, à régler sur l'épisode.)*

### Séparation des voix

*Choix de Claude, annoncé à l'utilisateur :* **pyannote**, qui demande un compte gratuit Hugging Face et un jeton, créé une fois. Le jeton est lu dans une variable d'environnement, jamais écrit dans `config.toml`. Le README explique comment le créer.

Risque connu, **à lever en premier** pendant la construction : pyannote amène PyTorch (plusieurs Go, avec ses propres bibliothèques CUDA), à faire cohabiter avec faster-whisper / ctranslate2 dans le même environnement Windows. Si la cohabitation casse l'existant, le constructeur peut, dans cet ordre de préférence : isoler la séparation des voix dans un processus ou un environnement à part ; ou choisir une autre bibliothèque de séparation des voix qui tourne sans PyTorch (par exemple via onnxruntime, déjà installé). Dans tous les cas la sortie est la même : des tours de parole par voix. Ne pas casser `live` et `transcribe`.

Whisper et la séparation des voix ne tiennent pas forcément ensemble dans 8 Go : les faire tourner **l'un après l'autre**, en libérant le premier.

Le nombre de personnages est inconnu à l'avance. Mieux vaut **trop de voix que pas assez** : l'utilisateur fusionne deux voix d'un même personnage en leur donnant le même nom, alors qu'il ne peut pas séparer deux personnages confondus sans tout reprendre à la main. Prévoir un moyen simple d'indiquer un nombre de voix (minimum / maximum) si le premier résultat est mauvais.

### Des mots aux répliques

- Chaque mot reçoit la voix du tour de parole qui le couvre (au plus proche s'il tombe dans un blanc).
- Une **réplique** est une suite de mots de la même voix. Elle se termine quand la voix change, quand un silence long sépare deux phrases, ou à un changement de scène.
- Les mots isolés attribués à une autre voix au milieu d'une phrase (erreur typique aux frontières) sont rattachés à la phrase, pas transformés en réplique d'un mot. *(Règle exacte : choix du constructeur.)*
- La ponctuation et les majuscules de Whisper sont conservées.

### Scènes provisoires et images

Une scène, au sens de la pièce, correspond à un **changement de décor ou de moment**, pas à un changement de plan (une scène de dialogue compte des dizaines de plans).

*Choix de Claude :* la préparation propose un découpage **provisoire** (changements de plan repérés par ffmpeg, regroupés par ressemblance d'image et par les silences de dialogue), et c'est la **séance de didascalies** qui le corrige en regardant les images : fusionner, couper, déplacer une frontière. Le découpage automatique n'a donc pas besoin d'être juste, seulement de ne pas être absurde ; en cas de doute, **couper trop plutôt que pas assez** (fusionner est plus facile que couper).

Pour chaque scène provisoire, la préparation fabrique :

- une **planche-contact** : une seule image regroupant plusieurs vignettes réparties dans la scène, chacune avec son heure dans l'épisode. C'est ce que l'IA regarde en premier : une image par scène au lieu de dizaines ;
- quelques **images pleines** aux mêmes instants, pour regarder un détail.

Taille et nombre des vignettes : choix du constructeur, avec pour repère qu'une séance doit pouvoir parcourir tout l'épisode (de l'ordre d'une centaine de planches) sans s'étouffer.

## Étape 2 — Distribution des rôles

`prepare` fabrique une **page HTML locale** (ouverte depuis le disque, sans serveur). Pour chaque voix, de la plus bavarde à la plus discrète :

- son numéro (`V01`…), son temps de parole et son nombre de répliques ;
- **trois ou quatre extraits sonores** à écouter (ses répliques les plus longues et les plus nettes) ;
- quelques **images** prises pendant ces répliques — avec l'avertissement que l'image montre parfois celui qui écoute ;
- quelques répliques écrites, avec leur heure.

L'utilisateur écrit les noms dans un **fichier de distribution** en texte simple, pré-rempli avec toutes les voix :

- un nom par voix (`V01 = "MARIE"`) ;
- **le même nom pour deux voix les fusionne** ;
- une valeur convenue pour **écarter** une voix (télévision allumée dans le décor, chanson du générique, voix off non voulue) ;
- une voix laissée vide reste sous son numéro dans le script, bien visible, pour être réglée plus tard.

Une fois rempli, ce fichier n'est jamais réécrit par une commande.

## Fichier du script

`theatre script` applique la distribution aux répliques et écrit **le fichier du script** : un fichier texte que l'on peut lire et corriger dans n'importe quel éditeur, et que `theatre epreuve` sait relire. C'est la **seule** source du texte imprimé : tout ce qui est mis en page en vient.

Si le fichier existe déjà, `script` refuse de l'écraser sauf demande explicite.

Ce qu'il doit pouvoir porter :

- le titre, le sous-titre (« pièce en *N* actes »), une ligne de création (« Représentée pour la première fois… ») et une dédicace, facultatifs ;
- la liste des personnages, une ligne de présentation chacun, et une ligne « La scène est à… » ;
- les actes ;
- les scènes, avec la liste des présents (« Marie, Paul, puis Léa ») ;
- les didascalies de scène (un paragraphe) et les indications de jeu attachées à une réplique (« sans lever les yeux ») ;
- les répliques : un nom, un texte ;
- des **repères invisibles à l'impression** : l'heure de début de chaque scène (pour retrouver les images), la marque « douteux » d'une réplique, et la **voix d'origine** de chaque réplique (`V07`).

*Choix de Claude sur les changements de distribution tardifs :* c'est à la relecture qu'on découvre un nom à changer ou deux voix confondues. Pas de commande pour réappliquer la distribution à un script déjà annoté : un nom se change par rechercher-remplacer, une réplique mal attribuée se corrige à la main. Mais la voix d'origine reste attachée à chaque réplique, y compris après une réattribution ou une coupe par la séance, pour qu'une telle commande reste possible plus tard et pour que le relecteur retrouve toutes les répliques d'une même voix.

À la sortie de `script`, le fichier contient les répliques dans l'ordre, groupées par scène provisoire, avec leurs repères ; pas encore d'actes ni de didascalies.

La syntaxe exacte est laissée au constructeur, avec trois exigences : une réplique par ligne ou par paragraphe, lisible sans documentation ; une erreur de syntaxe à la lecture donne un message qui indique la ligne ; relire puis réécrire un fichier ne change rien à son contenu.

## Étape 3 — Séance de didascalies

L'utilisateur ouvre Claude Code dans le projet et dit à l'IA de suivre le fichier de consignes du dossier de travail. **Ce fichier de consignes fait partie de la livraison** : il est versionné dans le projet et copié dans chaque dossier de travail par `prepare`. Il doit suffire à une IA qui ne sait rien de cette conversation.

### Ce que les consignes doivent contenir

- **Le but et le ton** : un cadeau ; une série télé traitée comme une édition de théâtre classique ; le décalage est voulu, il ne faut pas en rajouter par de l'humour dans les didascalies. Le sérieux fait le comique.
- **Où sont les choses** : le fichier du script, les planches-contact, les images pleines, la distribution, et comment retrouver les images d'une scène à partir de son repère.
- **Le travail, scène par scène** :
  1. regarder la planche-contact, lire les répliques ;
  2. corriger le découpage si besoin (fusionner deux scènes provisoires du même décor et du même moment, couper une scène qui change de lieu) ;
  3. écrire la liste des présents, dans l'ordre d'apparition ;
  4. écrire la didascalie d'ouverture : le lieu, le moment, ce qu'on voit en entrant ;
  5. ajouter les entrées, les sorties et les gestes marquants là où ils tombent ;
  6. noter l'avancement.
- **Puis, sur l'ensemble** : regrouper les scènes en **3 à 5 actes** selon les grands mouvements de l'histoire ; écrire la page « Personnages » (une ligne par rôle, tirée de ce que l'épisode montre) et « La scène est à… ».
- **Le style des didascalies** : brèves, au présent, en phrases simples (« Entre Léa. », « Il sort. », « Un temps. », « La cuisine, le soir. ») ; ce que verrait un spectateur dans la salle, jamais la caméra ; pas plus d'une ou deux indications de jeu par page ; aucune psychologie que le texte ne porte pas déjà.
- **Ce qu'il est interdit de toucher** : le texte des répliques. Retouches autorisées, et seulement celles-là :
  - la ponctuation et les majuscules ;
  - l'orthographe d'un nom de personnage, alignée sur la distribution ;
  - la réattribution d'une réplique à un autre personnage quand les images et le fil du dialogue rendent l'erreur de voix évidente ;
  - le découpage d'une réplique en deux quand deux personnages ont été confondus.
- **Les doutes** : tout ce que l'IA n'a pas pu trancher (réplique marquée douteuse qui ne veut rien dire, personnage non identifié, attribution incertaine, parole d'une chanson ou d'une télévision dans le décor) va dans un **fichier de doutes** avec l'heure dans l'épisode, pour la relecture. Dans le doute, ne pas corriger : signaler.
- **Ne rien inventer** : ni date de diffusion, ni nom d'acteur, ni lien de parenté non dit à l'écran. La ligne de création et la dédicace sont laissées vides pour l'utilisateur.
- **La reprise** : un fichier d'avancement tenu à jour (scènes faites, décisions prises sur les lieux et les personnages récurrents, pour rester cohérent : la même pièce de la maison porte le même nom d'un bout à l'autre). Une session interrompue ou une nouvelle IA reprend à partir de ce fichier, sans refaire ce qui est fait.
- **La fin** : lancer `theatre epreuve` pour vérifier que le fichier se lit sans erreur, puis rendre la main à l'utilisateur avec la liste des doutes. La séance de didascalies ne fait pas la mise en page : la relecture de l'utilisateur vient entre les deux.

## Étape 5 — Mise en page dans DesignCraft

Décision de l'utilisateur : la mise en page se fait dans **DesignCraft**, piloté par une IA à travers son MCP ; « une IA fait le gros du travail et je retoucherai à la fin ».

**Ce qu'un essai a montré** (2026-12-02, MCP de DesignCraft branché, moteur sans fenêtre, une page A4 de répliques inventées) :

- un texte placé dans un bloc **s'enchaîne tout seul** sur les pages suivantes, en ajoutant des pages (`file.place` ou `text.thread` avec `autoflow`) ;
- les **styles de paragraphe et de caractère** existent (petites capitales, interlettrage, italique, retraits, espacements), et se créent par commande ;
- un fichier **Markdown est placé tel quel**, avec ses `#` et ses `*` : il n'apporte pas de styles ;
- en revanche, un **chercher-remplacer par motif** (`find.change` avec `grep` et `paraStyle` / `charStyle`) applique un style à tous les paragraphes qui portent une balise et retire la balise dans le même geste. Une page ainsi composée ressemble de près à la maquette ;
- l'**export PDF** existe (`file.exportPdf`), ainsi que les pages types (« parents ») pour les éléments répétés ;
- **EB Garamond n'est pas installée** sur la machine : DesignCraft la remplace par une autre police. Source Serif 4, fournie avec DesignCraft, fonctionne.

**Conséquence pour le projet** : `theatre epreuve` écrit, en plus de l'épreuve, un **fichier texte balisé pour la mise en page** : un paragraphe par ligne, chaque paragraphe précédé d'une balise courte qui dit sa nature (acte, scène, présents, didascalie, nom, réplique…), les indications de jeu entourées d'une marque. L'IA de mise en page le place en un seul texte enchaîné, puis remplace chaque balise par son style. Les balises sont choisies pour ne jamais pouvoir se confondre avec du texte de réplique. *(Format exact : choix du constructeur ; il remplace la « forme structurée » évoquée plus haut si un seul fichier suffit.)*

**Ce qui reste à vérifier pendant la construction**, sur un extrait de plusieurs pages : le numéro de page automatique sur la page type ; le respect réel de « ne pas séparer le nom de sa réplique » (l'attribut est accepté sans erreur, son effet n'a pas été observé) ; le saut de page avant chaque acte ; le temps de composition sur un épisode entier. Si l'un de ces points manque, en parler à l'utilisateur plutôt que de bricoler page par page.

Le projet livre pour cette étape un **second fichier de consignes**, pour l'IA qui tiendra DesignCraft. Elle ne sait rien de cette conversation ; le fichier doit contenir :

- **le but et le ton** (les mêmes que pour les didascalies) ;
- **l'entrée** : la forme structurée du script produite par `theatre epreuve`, après la relecture de l'utilisateur ; ne jamais retaper ni corriger le texte pendant la mise en page ;
- **les règles de la maquette** ci-dessous ;
- **la façon de procéder dans DesignCraft** : créer le document A4 et ses styles, placer le fichier balisé en texte enchaîné, remplacer chaque balise par son style, poser le numéro de page sur la page type, composer d'abord un acte et le vérifier à l'œil (rendu d'une page comparé à la maquette), puis dérouler le reste, enregistrer le document et exporter un PDF ;
- **la reprise** : un fichier d'avancement (jusqu'où la composition est allée), comme pour les didascalies ;
- **la fin** : la liste de ce qui reste à retoucher à la main (coupures de page malheureuses, lignes creuses), puis rendre la main.

### Règles de la maquette « A — Classique »

Maquette choisie par l'utilisateur (fichier `.superpowers/brainstorm/767-1796238410/content/mise-en-page.html`, non versionné : **le copier dans le projet**, à côté des consignes, pour que l'IA de mise en page puisse le regarder).

- **Format** : A4 portrait, marges généreuses.
- **Caractère** : une garalde à empattements. *(Choix de Claude :)* EB Garamond, police libre que l'utilisateur installe une fois sur la machine (le README dit comment) ; à défaut, Source Serif 4, fournie avec DesignCraft. Les consignes demandent de vérifier qu'aucune police n'est manquante avant de composer. Corps de lecture confortable, de l'ordre de 11-12 points.
- **Page de titre** : le titre, le sous-titre, la ligne de création et la dédicace si elles sont remplies.
- **Page « Personnages »** : les rôles en petites capitales avec leur présentation, puis « La scène est à… ».
- **Acte** : « ACTE PREMIER », « ACTE II »… centré, lettres espacées, **en haut d'une nouvelle page**.
- **Scène** : « Scène 1 » centré en petites capitales ; dessous, la liste des présents en petites capitales plus petites. La numérotation des scènes reprend à 1 à chaque acte.
- **Didascalie de scène** : italique, centrée, plus étroite que le texte.
- **Réplique** : le nom du personnage centré en petites capitales sur sa ligne, le texte dessous, justifié. Une indication de jeu se place en italique entre parenthèses au début du texte.
- **Pied de page** : le numéro de page centré entre tirets (« — 7 — »), pas sur la page de titre.
- **Coupures de page** : un nom de personnage n'est jamais seul en bas de page, séparé de sa réplique ; un titre de scène n'est jamais séparé de ce qui le suit.
- **Typographie française** : guillemets « », espaces insécables avant `; : ! ?` et à l'intérieur des guillemets, tirets longs. *(Choix de Claude :)* appliquée par `theatre epreuve` dans la forme structurée, sans modifier le fichier du script, pour que la mise en page reçoive un texte déjà propre.

## Réglages et documentation

- Une section facultative dans `config.toml` pour ce qui mérite d'être réglé sans toucher au code (seuils de confiance, durée du silence qui coupe une réplique, nombre de vignettes).
- Le README reçoit une section qui décrit les six étapes, la création du jeton Hugging Face, et ce qu'il faut attendre de la qualité (voir ci-dessous).

## Ce qu'il faut attendre, et dire à l'utilisateur

- Les voix proches (enfants, deux personnages du même âge) seront parfois confondues, et la musique gêne la séparation. La relecture est une étape normale, pas un rattrapage.
- Les noms propres sont souvent mal orthographiés par Whisper.
- Les didascalies viennent d'images fixes : les lieux et les présents sortent bien, les mouvements beaucoup moins.

## Vérification

- **Logique pure, testée avec pytest** comme le reste du projet : mots → voix → répliques, application de la distribution (fusion, écart, voix non nommée), lecture et réécriture du fichier du script, règles de typographie, numérotation des actes et des scènes.
- **Modèles et ffmpeg** : derrière des fonctions injectables, comme `run_transcribe(cfg, model=...)` aujourd'hui ; un essai réel sur un extrait de quelques minutes fait partie de la construction.
- **Essai de bout en bout** sur un extrait court avant de lancer l'épisode entier : préparation, distribution, script, épreuve ; puis une scène mise en page dans DesignCraft et comparée à l'œil à la maquette.

## Laissé au constructeur

- Les noms des fichiers du dossier de travail et la syntaxe du fichier du script, dans les exigences ci-dessus.
- Le format de la forme structurée du script, la fabrication de l'épreuve HTML, et la bibliothèque de repérage des plans.
- Le détail des commandes DesignCraft dans les consignes de mise en page, et les valeurs fines des styles (corps, interlignage, espacements), à régler contre la maquette.
- Les seuils et heuristiques (répliques, scènes provisoires, segments douteux).
- Le découpage en modules, dans le style du projet.
