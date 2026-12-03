# Éditeur de script.txt, avec la vidéo à côté — conception

Date : 2026-12-03. Suite de [2026-12-02-script-de-theatre-design.md](2026-12-02-script-de-theatre-design.md) : même
commande `theatre`, même dossier de travail `data/theatre/<nom>/`, même fichier `script.txt`.

## L'intention

La transcription confond des voix proches (enfants, une mère et sa fille) et coupe parfois une phrase au mauvais
endroit. La séance de didascalies en corrige une partie ; le reste, l'utilisateur le corrige en relisant. Aujourd'hui
il le fait dans un éditeur de texte, en respectant la syntaxe de `script.txt` à la main (repères `{V01}` à recopier,
lignes à couper et à recoller), et sans voir ni entendre la scène.

L'éditeur rend cette relecture directe : **la pièce mise en forme à gauche, la vidéo à droite ; on clique sur une
réplique et la vidéo s'y place ; on écoute, on corrige le texte, on change qui parle, on coupe ou on recolle une
réplique** — sans jamais voir la syntaxe du fichier.

Utilisateur : une seule personne, non développeur, sur sa machine Windows, avec Chrome ou Edge.

## Ce que l'utilisateur a décidé

**L'écran** (maquette validée : `.superpowers/brainstorm/68-1796290247/content/editeur.html`, non versionnée ; elle
montre les deux menus ouverts en même temps pour l'exemple, un seul s'ouvre à la fois) :

- **À gauche, le texte mis en forme**, proche de l'impression sans être le rendu final : actes et scènes numérotés,
  présents, didascalies en italique, nom centré au-dessus de chaque réplique, texte de la réplique dessous.
- **À droite, la vidéo** de l'épisode, avec l'heure courante et une barre de progression.

**Les gestes :**

| Geste | Effet |
|---|---|
| clic (gauche) sur une réplique | la vidéo se place au début de cette réplique ; le curseur se met dans le texte |
| `Ctrl` + `Espace` | lecture / pause de la vidéo |
| `Ctrl` + `←` / `Ctrl` + `→` | vidéo 5 s en arrière / en avant |
| `Tab` / `Maj` + `Tab` | réplique suivante / précédente (la vidéo suit) |
| flèches seules, frappe au clavier | déplacement et modification du texte de la réplique, comme dans un traitement de texte |
| `Ctrl` + `F` | la recherche du navigateur (rien à construire) |
| clic sur un nom | menu des personnages, **les présents de la scène d'abord**, puis, sous un filet, tous les autres : choisir change qui dit la réplique ; bouton **Supprimer** : la réplique rejoint celle d'avant (son texte s'ajoute à la fin de la réplique précédente) |
| clic droit dans le texte d'une réplique | coupe la réplique à cet endroit et ouvre le menu des personnages pour choisir qui dit la suite |

`Espace` seul tape une espace (le texte est éditable) : c'est pourquoi la lecture est sur `Ctrl` + `Espace`.

**Tout se modifie** : le texte et le personnage des répliques, mais aussi les didascalies, les présents, les scènes,
les actes et la page des personnages.

**Les présents pilotent le menu** : changer la ligne des présents au début d'une scène met à jour le menu des
personnages de cette scène (les présents d'abord).

**Ce qui n'est pas demandé :**

- pas d'annulation (`Ctrl` + `Z` de l'éditeur) ;
- pas de recherche intégrée (`Ctrl` + `F` du navigateur suffit) ;
- **aucune session Claude ne modifie `script.txt` pendant que l'éditeur est ouvert** : pas de gestion de conflit
  entre deux écrivains.

## Buts, non-buts, anti-buts

**Buts**

- Corriger qui parle, couper et recoller des répliques, corriger le texte, en voyant et en entendant la scène.
- Reprendre aussi ce qu'a fait la séance de didascalies : didascalies, présents, découpage en scènes et en actes,
  page des personnages.
- Ne jamais avoir à connaître la syntaxe de `script.txt`.
- Retrouver le bon endroit de la vidéo d'un clic.

**Non-buts**

- Remplacer la séance de didascalies : l'éditeur sert à corriger et à compléter, pas à écrire toute la mise en
  scène d'un épisode.
- La mise en page finale : elle reste dans DesignCraft.
- Un usage à plusieurs, à distance, ou sur un autre appareil que la machine qui a les fichiers.

**Anti-buts** (ce qui ferait de l'éditeur un échec même s'il « marche ») :

- **perdre ou abîmer du travail** : un `script.txt` tronqué, une réplique perdue, des didascalies ou une ligne
  d'en-tête disparues, des repères de voix `{…}` effacés ;
- une vidéo qui tombe à côté de la réplique cliquée au point de devoir chercher à la main à chaque fois ;
- devoir apprendre une syntaxe ou lancer une commande entre deux corrections.

## Contraintes

- **Les règles de `script.txt` restent celles de la conception du script de théâtre** et du module `playscript`
  (lecture `parse_play`, écriture `format_play`). Après chaque enregistrement, le fichier doit relire sans erreur par
  `theatre epreuve`.
- **Les repères suivent les règles des consignes de didascalies** (§ 3 et § 7 de `CONSIGNES-didascalies.md`) :
  - réplique coupée : chaque moitié garde le repère `{…}` d'origine ;
  - répliques réunies : repères réunis, chaque voix une fois (`{V01}` + `{V03}` → `{V01+V03}`), le `?` gardé si l'une
    était douteuse ;
  - réplique donnée à un autre personnage : le repère de voix d'origine ne change pas.
- **La vidéo de l'épisode est celle qui a servi à `theatre prepare`** (chemin dans `prepare.json`). Elle peut être
  grosse (3,4 Go pour un épisode en 1080p) : elle n'est ni copiée ni chargée en entier ; le navigateur doit pouvoir
  s'y déplacer librement.
- **Format vidéo** : l'épisode d'essai est un `.mkv` H.264 + AAC (avec des sous-titres et des images jointes). Chrome
  et Edge lisent en général cette combinaison ; à vérifier sur l'épisode d'essai. Si le navigateur ne la lit pas, la
  solution de repli est une copie sans réencodage dans un conteneur MP4 (`ffmpeg -c copy`, environ une minute),
  rangée dans le dossier de travail et faite une seule fois, avec un message qui dit ce qui se passe.
- **Les heures de la vidéo et celles des fichiers du dossier de travail** sont comptées depuis le début du fichier
  vidéo, même pour un extrait traité avec `--debut` (c'est déjà la règle de `prepare`).
- Lancement par une commande du projet, comme le reste : `python -m cnews_tts theatre editer <nom>`. Elle ouvre le
  navigateur sur l'éditeur ; l'arrêt se fait par `Ctrl` + `C` dans la console.
- Local uniquement : le serveur n'écoute que sur la machine elle-même (127.0.0.1), pas sur le réseau.
- Rien qui parte sur Internet ; pas de dépendance nouvelle si la bibliothèque standard suffit. Le projet sert déjà
  des pages avec `http.server` (module `game`).
- Tests : la logique (couper, réunir, changer de personnage, retrouver l'heure d'une réplique, enregistrer) est
  testée avec pytest comme le reste du projet, sur du texte inventé ; pas d'extrait de l'épisode dans le dépôt.

## Mes choix (à vérifier par l'utilisateur)

- **Enregistrement automatique** : chaque changement (texte, nom, coupe, fusion) est écrit dans `script.txt` aussitôt,
  par écriture atomique (fichier temporaire puis remplacement). Pour une frappe de texte, l'écriture se fait quand on
  quitte la réplique ou après une courte pause. Un indicateur discret dit « enregistré ». Sans annulation, une copie
  `script.txt.avant-edition` est faite une fois, à l'ouverture de l'éditeur, pour pouvoir revenir en arrière en cas
  de malheur.
- **Les textes** (didascalies, présents, page des personnages, lieu, titre, sous-titre, création, dédicace) se
  corrigent en tapant directement dedans, comme les répliques.
- **Le clic droit** propose, en plus de « couper la réplique ici » : « insérer une didascalie ici », « nouvelle
  scène ici », « nouvel acte ici ». Une nouvelle scène commence à l'endroit cliqué (la réplique est coupée si le
  clic tombe en son milieu) ; elle reçoit le repère d'heure de sa première réplique, une ligne de présents vide à
  remplir, et rien d'autre.
- **Un clic sur le titre d'une scène ou d'un acte** propose « Supprimer » : la scène rejoint celle d'avant (ses
  présents et sa didascalie d'ouverture deviennent une didascalie à cet endroit, pour ne rien perdre), l'acte
  rejoint l'acte d'avant. Grisé sur la première scène de la pièce et le premier acte.
- **Une didascalie** se supprime par un bouton qui apparaît quand le curseur est dedans.
- **La numérotation** des actes et des scènes se refait toute seule à l'écran, comme à l'impression.
- **Les personnages du menu** : les présents de la scène d'abord, dans leur ordre ; puis, sous un filet, tous les
  autres noms (page des personnages et répliques de la pièce), sans doublon, dans l'ordre de la page des
  personnages. Un nom des présents est reconnu en le comparant aux personnages connus, sans tenir compte des
  majuscules (« la mère de Romane » ↔ `LA MÈRE DE ROMANE`) ; la ligne des présents se découpe aux virgules, à
  « puis » et à « et ».
- **Un nouveau personnage** se crée en écrivant son nom dans les présents d'une scène (il apparaît alors dans le
  menu, en capitales) ou dans la page des personnages. Il n'est pas ajouté d'office à la page des personnages.
- **Les indications de jeu** `NOM (jeu): …` s'affichent en italique à côté du nom et sont gardées telles quelles ;
  elles suivent la réplique (après une coupe, elles restent sur la première moitié).
- **Supprimer** n'est possible que si l'élément juste au-dessus, dans la même scène, est une réplique : sur la
  première réplique d'une scène, ou sous une didascalie, le bouton est grisé (avec une bulle qui dit pourquoi). Sinon
  le texte passerait de l'autre côté de la didascalie, ou dans une autre scène.
- **Réunir deux répliques qui ont chacune une indication de jeu** : celle de la seconde n'est pas perdue, elle entre
  dans le texte réuni, entre parenthèses, à l'endroit de la jonction.
- **Donner une réplique au même personnage que la réplique d'avant** ne les réunit pas d'office : deux répliques
  du même nom à la suite restent deux répliques ; on les réunit avec « Supprimer ».
- **Les repères de voix `{…}`** ne s'affichent pas dans l'éditeur (ils encombreraient la lecture) ; ils restent dans
  le fichier et suivent les règles ci-dessus. L'épreuve continue de les montrer en marge.
- **Vidéo introuvable** (déplacée depuis `prepare`) : l'éditeur s'ouvre quand même, le panneau vidéo dit quel fichier
  il cherchait ; une option `--video <fichier>` permet de lui en indiquer un autre.
- **L'épreuve et le texte pour la mise en page ne sont pas refaits tout seuls** : après l'édition, on lance
  `theatre epreuve` comme aujourd'hui ; la console de l'éditeur le rappelle à l'arrêt.
- **Couper** au tout début ou à la toute fin d'une réplique ne fait rien (pas de moitié vide).
- **Les répliques douteuses** gardent leur filet rouge ; une réplique corrigée à la main reste marquée douteuse (le
  `?` est une information sur le son, pas sur le texte).
- **La réplique en cours** est surlignée, et la page fait défiler le texte pour la garder visible quand on passe à la
  suivante avec `Tab`.

## Ce qui est laissé au constructeur

- **Retrouver l'heure d'une réplique.** `script.txt` ne la garde pas : seules les scènes ont un repère `[HH:MM:SS]`.
  Les heures sont dans `mots.json` (chaque mot) et `repliques.json` (chaque réplique d'origine). La méthode
  (alignement du texte des répliques sur la suite des mots, aidé par les repères de scène et de voix) est au choix
  du constructeur, avec ce résultat attendu :
  - une réplique non retouchée tombe **à une seconde près** de son début ;
  - une réplique coupée : la seconde moitié tombe au début de ses propres mots ;
  - une réplique au texte corrigé tombe sur le premier mot qui correspond encore ;
  - une réplique sans correspondance (écrite à la main) tombe sur la fin de la réplique d'avant, ou au début de la
    scène ; jamais d'erreur.
  Rien n'est ajouté à `script.txt` pour cela, sauf si le constructeur montre que c'est indispensable, et alors sans
  changer ce qu'un humain lit ni casser la syntaxe.
- L'aspect des boutons et des menus de scène, d'acte et de didascalie (discrets, dans l'esprit de la maquette).
- Comment le serveur sert la vidéo pour que le navigateur puisse s'y déplacer (requêtes par plages d'octets) et
  comment il reçoit les modifications.
- Le rendu exact (polices, marges) : proche de la maquette, sans viser l'imprimé.
- Le comportement de la touche `Tab` dans le dernier élément, de `Ctrl` + `→` au-delà de la fin, etc. : le plus
  naturel.

## Vérification

- **Tests pytest** sur du texte inventé : couper, réunir, changer de personnage (repères conformes aux consignes),
  insérer et supprimer une didascalie, une scène, un acte (rien de perdu), menu des personnages tiré des présents,
  enregistrement qui relit sans erreur et garde intacts en-tête, personnages, didascalies, présents, actes et
  scènes ; alignement des heures pour les cas de la liste ci-dessus ; serveur : lecture d'une plage d'octets de la
  vidéo, réception d'une modification.
- **Essai réel** sur le dossier de l'extrait (`Famille.d.accueil.S01E01…`) dans Edge : la vidéo `.mkv` se lit et se
  déplace (sinon la solution de repli MP4), clic sur dix répliques prises au hasard et écart mesuré avec leur heure
  dans `repliques.json`, une coupe, une fusion et un changement de personnage, puis `theatre epreuve` sans erreur.
- **Le README** reçoit le geste et la commande, dans la section du script de théâtre (étape de relecture).
