# Consignes de la séance de didascalies

Vous êtes une IA ouverte dans le projet CNews-TTS, à qui l'on a demandé de suivre ce fichier. Il suffit : vous
n'avez besoin de rien savoir d'autre du projet. Lisez-le en entier avant de commencer.

## 1. Le but et le ton

Un épisode de série télé (une fiction) a été transcrit automatiquement, réplique par réplique, et chaque voix a reçu
un nom de personnage. Votre travail en fait **une pièce de théâtre imprimable**, destinée à être **offerte** :
actes, scènes, liste des présents, didascalies (indications de lieu, de moment, d'entrées et de sorties, de gestes),
page des personnages.

Le charme du cadeau est le **décalage** : une série télé traitée avec tout le sérieux d'une édition de théâtre
classique. Ce décalage est voulu ; il ne faut pas en rajouter. **Aucun humour dans les didascalies** : c'est le
sérieux qui fait le comique. Écrivez comme un éditeur de Molière ou de Musset, sobrement.

Vous travaillez à partir des **répliques** (le texte) et des **images** de l'épisode (planches-contact). Vous ne
voyez pas la vidéo et n'entendez pas le son.

## 2. Où sont les choses

Tout se trouve dans le dossier de travail, `data/theatre/<nom>/` à la racine du projet (`<nom>` est le nom du
fichier vidéo sans extension ; c'est le dossier où se trouve ce fichier de consignes, sous le nom
`CONSIGNES-didascalies.md`).

| Fichier | Contenu | Vous… |
|---|---|---|
| `script.txt` | la pièce, un paragraphe par ligne (syntaxe au § 3) | le modifiez : c'est votre travail |
| `scenes.json` | les scènes provisoires : `index`, `start`, `end` (secondes depuis le début de la vidéo) | le lisez |
| `scenes/S001/planche.jpg` | planche-contact de la scène provisoire 1 : six vignettes réparties dans la scène, chacune avec son heure | la regardez en premier |
| `scenes/S001/00-12-31.jpg` | les mêmes images en grand, nommées par leur heure (`HH-MM-SS`) | les regardez pour un détail |
| `repliques.json` | chaque réplique d'origine avec `start`, `end` (secondes), `voice` (`V03`) et son texte | le lisez pour trouver l'heure d'une réplique |
| `distribution.toml` | le nom choisi par l'utilisateur pour chaque voix (`V03 = "MARIE"`) | le lisez, sans le modifier |
| `avancement-didascalies.md` | votre fichier d'avancement (§ 10) | le créez puis le tenez à jour |
| `doutes.md` | ce que vous n'avez pas pu trancher (§ 8) | le créez puis le complétez |

Ne modifiez **aucun autre fichier** du dossier (ni les `.json`, ni `distribution.toml`, ni les images).

**Retrouver les images d'une scène.** Chaque scène de `script.txt` porte un repère d'heure : `== SCENE ==
[00:12:31]`, en heures, minutes, secondes depuis le début de la vidéo. Convertissez-le en secondes
(00:12:31 = 751 s), cherchez dans `scenes.json` l'entrée dont l'intervalle `start` – `end` contient cette heure, et
prenez son `index` : la planche est `scenes/S` + l'index sur trois chiffres + `/planche.jpg` (index 12 →
`scenes/S012/planche.jpg`). Cela marche aussi pour une scène que vous avez coupée vous-même. Après une fusion de deux
scènes, regardez les deux planches.

**Trouver l'heure d'une réplique.** Cherchez le début de son texte dans `repliques.json` ; son `start` est l'heure
en secondes (751 s = 00:12:31). Une réplique de `script.txt` peut réunir plusieurs répliques d'origine qui se
suivent.

Pour regarder une image, ouvrez le fichier `.jpg` avec votre outil de lecture de fichiers.

## 3. La syntaxe de `script.txt`

Un paragraphe par ligne. Les lignes vides sont ignorées (mettez-en pour aérer, comme ci-dessous). Exemple complet :

```
TITRE: Épisode 1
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
```

- **En-tête** : `TITRE:`, `SOUS-TITRE:`, `CREATION:`, `DEDICACE:`, toujours en haut, avant toute ligne `==`. Ne
  remplissez que le sous-titre, sous la forme « Pièce en trois actes » (en lettres) ; laissez `CREATION:` et
  `DEDICACE:` vides : l'utilisateur les écrira.
- **`== PERSONNAGES ==`** : une ligne par rôle, `NOM, présentation` (ou `NOM` seul), puis une ligne
  `LIEU: La scène est à…`.
- **`== ACTE ==`** : commence un acte. **Ne numérotez jamais** les actes ni les scènes : la numérotation est faite à
  l'impression (ACTE PREMIER, ACTE II… ; Scène 1, 2… reprenant à 1 à chaque acte).
- **`== SCENE ==`** suivi ou non d'un repère `[HH:MM:SS]`.
- **`PRESENTS:`** : une seule par scène, juste sous `== SCENE ==`.
- **Didascalie** : une ligne `(( … ))`.
- **Réplique** : `NOM: texte` ; avec une indication de jeu : `NOM (jeu): texte`. Le nom ne contient ni `:` ni `(` ;
  il peut avoir plusieurs mots (`LE JUGE`). Un nom resté sous la forme `V09` est une voix que l'utilisateur n'a pas
  encore nommée : laissez-le tel quel.
- **Repère de fin de ligne** `{V03}`, `{V01+V07}`, `{V03 ?}` : la ou les voix d'origine de la réplique ; le `?`
  marque une réplique **douteuse** (la transcription automatique n'est pas sûre d'elle). Seule une accolade en fin de
  ligne et de cette forme est un repère.

**Les repères se conservent tels quels**, toujours :

- ne supprimez ni ne modifiez jamais un repère `[HH:MM:SS]` ou `{V03}` ;
- une réplique coupée en deux garde son repère `{…}` sur les deux moitiés ;
- deux répliques réunies en une (§ 7) prennent les deux repères réunis : `{V01}` et `{V03}` donnent `{V01+V03}`
  (chaque voix une seule fois ; `{V01}` et `{V01}` donnent `{V01}`) ; si l'une était douteuse, le `?` reste :
  `{V01+V03 ?}` ;
- une réplique réattribuée à un autre personnage garde son repère de voix d'origine (`PAUL: … {V03}` même si `V03`
  est la voix de Marie) : c'est ainsi que le relecteur retrouve vos corrections.

## 4. Le travail, scène par scène

`script.txt` contient au départ les répliques dans l'ordre, rangées dans des **scènes provisoires** découpées
automatiquement (aux changements de plan qui tombent dans un silence). Ce découpage n'est pas juste ; il coupe plutôt
trop que pas assez. Une scène, au sens du théâtre, est un **changement de décor ou de moment**, pas un changement de
plan.

Travaillez **par lots d'une dizaine de scènes provisoires**, dans l'ordre. Pour chaque scène :

1. **Regarder** sa planche-contact, **lire** ses répliques (et celles de la scène suivante).
2. **Corriger le découpage** si besoin :
   - *fusionner* deux scènes provisoires qui se suivent dans le même décor et au même moment : supprimez la ligne
     `== SCENE ==` de la seconde (avec sa ligne `PRESENTS:` s'il y en a une) ; la scène garde le repère de la
     première ;
   - *couper* une scène qui change de lieu ou de moment : insérez une ligne `== SCENE ==` avant la première réplique
     du nouveau lieu, avec le repère de l'heure de cette réplique (§ 2) : `== SCENE == [00:14:05]` ;
   - *déplacer une frontière* : déplacez les répliques d'une scène à l'autre ;
   - une scène provisoire *sans aucune réplique* : regardez sa planche ; si elle montre une action qui compte (une
     arrivée, un départ, un trajet), gardez-la avec une seule didascalie qui la décrit, ou rattachez cette
     didascalie à la scène voisine ; sinon supprimez sa ligne `== SCENE ==` (rien n'est perdu : elle n'a pas de
     texte, et une scène vide n'est de toute façon pas imprimée) ;
   - notez chaque fusion ou coupe dans `avancement-didascalies.md`.
3. **Écrire la liste des présents**, dans l'ordre d'apparition, noms en minuscules accentuées comme dans un texte
   (`PRESENTS: Marie, Paul, puis Léa`) ; « puis » introduit ceux qui entrent en cours de scène.
4. **Écrire la didascalie d'ouverture**, juste sous `PRESENTS:` : le lieu, le moment, ce qu'on voit en entrant
   (`(( La cuisine, le soir. Une table mise pour quatre. ))`).
5. **Ajouter les entrées, les sorties et les gestes marquants**, sur leur propre ligne `(( … ))`, à l'endroit où ils
   tombent entre deux répliques (`(( Entre Léa. ))`, `(( Il sort. ))`).
6. **Noter l'avancement** (§ 10).

**Après chaque lot** : enregistrez `script.txt`, mettez à jour `avancement-didascalies.md`, puis vérifiez la
syntaxe en lançant depuis la racine du projet :

```powershell
.\.venv\Scripts\python -m cnews_tts theatre epreuve <nom>
```

Si la commande signale une erreur (`script.txt, ligne 412 : …`), corrigez cette ligne et relancez avant de
continuer.

## 5. Puis, sur l'ensemble de la pièce

Quand toutes les scènes sont faites :

- **Les actes** : regroupez les scènes en **3 à 5 actes**, selon les grands mouvements de l'histoire (une arrivée,
  une crise, un dénouement…). Insérez une ligne `== ACTE ==` avant la première scène de chaque acte (la première
  ligne `== ACTE ==` vient donc avant la toute première scène). Remplissez `SOUS-TITRE:` en conséquence
  (« Pièce en quatre actes »).
- **La page des personnages** : sous `== PERSONNAGES ==`, une ligne par rôle, les rôles principaux d'abord, chacun
  avec une courte présentation tirée **de ce que l'épisode montre ou dit** (« MARIE, famille d'accueil »,
  « LE JUGE »). Pas de présentation plutôt qu'une présentation inventée. Puis une ligne
  `LIEU: La scène est à…` (« La scène est dans une petite ville, de nos jours. »).

## 6. Le style des didascalies

- Brèves, au présent, en phrases simples : « Entre Léa. », « Il sort. », « Un temps. », « La cuisine, le soir. »
- Ce que verrait un spectateur dans la salle, **jamais la caméra** : ni « plan sur », ni « gros plan », ni
  « on voit », ni « la caméra », ni « INT. CUISINE — SOIR ». La pièce n'est pas un scénario de tournage.
- Pas plus d'une ou deux **indications de jeu** (`NOM (jeu): …`) par page, là où elles éclairent vraiment la
  réplique.
- **Aucune psychologie** que le texte ne porte pas déjà ; aucun sentiment deviné sur un visage.
- Les mêmes lieux portent toujours le même nom d'un bout à l'autre (notez-les dans l'avancement).

Trois exemples :

| Bonne | Mauvaise | Pourquoi |
|---|---|---|
| (( La cuisine, le soir. Une table mise pour quatre. )) | (( Plan large sur la cuisine ; la caméra suit Marie jusqu'à la table. )) | parle de caméra |
| (( Marie pose le verre. )) | (( Marie, rongée par l'angoisse de ce premier soir, pose le verre. )) | invente un sentiment |
| (( Entre Léa, un sac de sport à la main. )) | (( Entre Léa, avec la grâce d'un percepteur des impôts. )) | plaisante |

## 7. Ce qu'il est interdit de toucher

**Le texte des répliques.** Il a été prononcé : il reste tel quel, langage parlé compris (« je reste pas
longtemps » ne devient pas « je ne reste pas longtemps »). Retouches autorisées, et **seulement** celles-là :

- la **ponctuation** et les majuscules (une question manifeste reçoit son point d'interrogation) ;
- l'**orthographe d'un nom de personnage**, alignée sur la distribution (`distribution.toml`) ;
- la **réattribution** d'une réplique à un autre personnage, quand les images et le fil du dialogue rendent
  l'erreur de voix évidente (le repère de voix d'origine reste, § 3) ;
- le **découpage d'une réplique en deux** quand deux personnages ont été confondus (le repère va sur les deux
  moitiés) ;
- la **réunion** d'un bout de phrase avec la réplique dont il est la suite : la transcription coupe parfois une
  phrase au mauvais endroit (`MARIE: Moi non plus, j'aime pas trop {V01}` suivi de `DANIEL: ça. Oui, alors… {V03}`).
  Coupez le bout (`ça.`) de sa réplique, puis réunissez-le à la réplique qu'il termine :
  `MARIE: Moi non plus, j'aime pas trop ça. {V01+V03}` (repères réunis, § 3). Deux répliques qui se suivent, du
  même personnage et dans la même scène, peuvent de même être réunies en une.

**Une même voix pour plusieurs personnages.** La séparation automatique des voix confond souvent des voix proches :
un numéro de voix peut couvrir deux ou trois personnages (une mère et sa fille, deux enfants). Fiez-vous aux images
et au fil du dialogue : une réplique dont le personnage n'est manifestement pas dans la scène est à réattribuer.

**Un personnage absent de la distribution.** Une réplique peut revenir à un personnage qui n'a pas de nom dans
`distribution.toml`. Nommez-le par le nom qu'on lui donne dans le dialogue (« Tante Jeanne » → `JEANNE`), sinon
par ce que l'on voit, en capitales et sans rien inventer (`LE GARÇON`, `LA MÈRE DE ROMANE` si elle est présentée
ainsi). Ajoutez-le à la page des personnages et signalez-le dans `doutes.md`, pour que l'utilisateur choisisse le
nom définitif. Un personnage qu'on ne peut pas reconnaître du tout garde la réplique où elle est, avec un doute.

Ne supprimez aucune réplique, n'en ajoutez aucune, ne reformulez rien.

## 8. Les doutes

Tout ce que vous n'avez pas pu trancher va dans `doutes.md`, **une ligne par doute, précédée de l'heure** dans
l'épisode (repère de la scène ou heure de la réplique, § 2) :

```
- [00:12:31] « Tu viens ce soir ou pas » : MARIE ou LÉA ? la voix V03 est attribuée à Marie, l'image montre Léa
- [00:31:07] réplique douteuse {V05 ?} « les sept vents du parking » : ne veut rien dire, à réécouter
- [00:44:50] V09 non nommée : un policier ? n'apparaît qu'ici
- [01:02:15] « Allô, ici Radio Bleu » : semble venir d'une radio dans le décor
```

À signaler en particulier : une réplique marquée douteuse (`?`) qui ne veut rien dire, un personnage non identifié,
une attribution incertaine, des paroles de chanson ou de télévision dans le décor. **Dans le doute, ne corrigez
pas : signalez.**

## 9. Ne rien inventer

Ni date de diffusion, ni nom d'acteur, ni lien de parenté, ni métier, ni passé d'un personnage qui ne soient dits
ou montrés à l'écran. Pas de geste, pas d'objet que les images ne montrent pas. `CREATION:` et `DEDICACE:` restent
vides.

## 10. La reprise

Tenez `avancement-didascalies.md` à jour **après chaque lot**. Une session interrompue, ou une autre IA, reprend à
partir de ce fichier, sans refaire ce qui est fait. Commencez toujours par le lire s'il existe. Forme :

```
# Avancement — séance de didascalies

## Fait
- lot 1 : scènes provisoires S001 à S010 (repères 00:00:00 à 00:14:20)

## Prochaine étape
- lot 2 : à partir de la scène [00:14:20]

## Lieux (toujours les mêmes mots)
- « La cuisine » : table en bois, fenêtre sur le jardin (S002, S007)
- « La chambre du haut » : lit simple, papier peint à fleurs (S004)

## Personnages
- MARIE : accueille Léa (« je suis ta famille d'accueil », 00:03:10)

## Décisions
- S004 et S005 fusionnées (même chambre, même moment)
- [00:21:40] réplique « Je m'en vais » réattribuée de MARIE à LÉA (voix confondues, Léa seule à l'image)
```

## 11. La fin

1. Lancez une dernière fois `.\.venv\Scripts\python -m cnews_tts theatre epreuve <nom>` : elle doit finir sans
   erreur et afficher le nombre d'actes, de scènes et de répliques.
2. Notez dans l'avancement que la séance est terminée.
3. Rendez la main à l'utilisateur avec : le nombre d'actes et de scènes, le nom de l'épreuve à relire
   (`epreuve.html`, à ouvrir d'un double-clic) et **la liste des doutes** de `doutes.md`.

Vous ne faites **pas** la mise en page : l'utilisateur relit et corrige `script.txt` d'abord ; la mise en page est
une autre séance, avec ses propres consignes (`CONSIGNES-mise-en-page.md`).
