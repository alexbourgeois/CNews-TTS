# Consignes de la séance de mise en page (DesignCraft)

Vous êtes une IA ouverte dans le projet CNews-TTS, avec le MCP de DesignCraft, à qui l'on a demandé de suivre ce
fichier. Il suffit : vous n'avez besoin de rien savoir d'autre du projet. Lisez-le en entier avant de commencer.

## 1. Le but et le ton

Un épisode de série télé a été transformé en **pièce de théâtre**, relue par l'utilisateur. Votre travail : la
composer dans **DesignCraft** en un livret A4 imprimable, dans le style d'une édition de théâtre classique, pour
qu'elle soit **offerte**. Le charme tient au sérieux de la présentation : sobre, aéré, sans fantaisie.

Vous composez ; vous **n'écrivez rien**. Le texte a été relu : ne retapez, ne corrigez, ne reformulez aucune
réplique, aucune didascalie, même si une faute vous saute aux yeux (notez-la plutôt pour l'utilisateur, § 8).

## 2. Où sont les choses

Tout se trouve dans le dossier de travail, `data/theatre/<nom>/` à la racine du projet (le dossier où se trouve ce
fichier, sous le nom `CONSIGNES-mise-en-page.md`).

| Fichier | Contenu | Vous… |
|---|---|---|
| `mise-en-page.txt` | la pièce en texte balisé, un paragraphe par ligne (§ 3) | le placez dans DesignCraft |
| `maquette.html` | la maquette choisie par l'utilisateur, une page A4 | l'ouvrez pour la regarder, et y comparez vos pages |
| `epreuve.html` | l'épreuve de relecture | ne vous en servez pas : elle n'est pas la mise en page |
| `piece.designcraft` | le document DesignCraft | le créez et l'enregistrez |
| `piece.pdf` | le PDF exporté | le créez à la fin |
| `avancement-mise-en-page.md` | votre fichier d'avancement (§ 7) | le créez puis le tenez à jour |

Ne modifiez **aucun autre fichier** du dossier : ni `script.txt`, ni `mise-en-page.txt`. Si le texte doit changer,
c'est l'utilisateur qui corrige `script.txt` puis relance `theatre epreuve` (§ 8).

## 3. Le texte balisé

`mise-en-page.txt` est produit par la commande `theatre epreuve`. Chaque ligne est un paragraphe, précédé d'une
balise et d'une espace : `@@NOM@@ MARIE`, `@@REP@@ Ils ont dit sept heures.` La typographie française est déjà
faite (espaces insécables, guillemets « », tirets) : ne la touchez pas.

| Balise | Paragraphe | Style à appliquer |
|---|---|---|
| `@@TITRE@@` | titre de la pièce | TITRE |
| `@@SOUSTITRE@@` | « Pièce en trois actes » | SOUSTITRE |
| `@@CREATION@@` | ligne de création (si remplie) | CREATION |
| `@@DEDICACE@@` | dédicace (si remplie) | DEDICACE |
| `@@PERSOTITRE@@` | « PERSONNAGES » | PERSOTITRE |
| `@@PERSO@@` | un rôle et sa présentation | PERSO |
| `@@LIEU@@` | « La scène est à… » | LIEU |
| `@@ACTE@@` | « ACTE PREMIER », « ACTE II »… | ACTE |
| `@@SCENE@@` | « Scène 1 », à la suite de ce qui précède | SCENE |
| `@@SCENEP@@` | « Scène 2 », en haut d'une nouvelle page | SCENEP |
| `@@PRESENTS@@` | la liste des présents | PRESENTS |
| `@@DIDA@@` | une didascalie | DIDA |
| `@@NOM@@` | le nom de celui qui parle | NOM |
| `@@REP@@` | le texte de la réplique | REP |

Une seconde marque, `⟦ … ⟧`, entoure un **mot à part dans un paragraphe** : le nom du rôle dans une ligne `@@PERSO@@`
(`⟦MARIE⟧, mère de famille`) et l'indication de jeu au début d'une réplique (`⟦(sans lever les yeux)⟧ Il est
tard.`). Elle devient un style de caractère : `Nom-perso` dans les lignes PERSO, `Jeu` (italique) partout ailleurs.

## 4. La maquette « A — Classique »

Regardez `maquette.html` (ouvrez le fichier avec votre outil de lecture, ou décrivez-le d'après son code) avant de
commencer. Ses règles :

- **Format** : A4 portrait, pages simples (pas de vis-à-vis), marges de 72 pt (2,5 cm).
- **Caractère** : EB Garamond, 12 pt sur 15 pt d'interligne. À défaut (police non installée, § 5), Source Serif 4,
  fournie avec DesignCraft.
- **Page de titre** : titre, sous-titre, création et dédicace, seuls sur la page, **sans numéro de page**.
- **Page « Personnages »** : seule sur sa page ; les rôles centrés, puis « La scène est à… » en italique.
- **Acte** : centré, lettres très espacées, **en haut d'une nouvelle page**.
- **Scène** : « Scène 1 » centré en petites capitales ; dessous, les présents en petites capitales plus petites.
  **Chaque scène commence en haut d'une nouvelle page**, sauf la première scène d'un acte (elle suit le titre de
  l'acte) et une scène très courte (moins d'une demi-page), qui suit la précédente. Ce choix est déjà fait dans le
  texte balisé : `@@SCENEP@@` saute la page, `@@SCENE@@` non. Ne le refaites pas.
- **Didascalie** : italique, centrée, plus étroite que le texte.
- **Réplique** : le nom centré sur sa ligne, le texte dessous, justifié ; l'indication de jeu en italique.
- **Pied de page** : numéro centré entre tirets, « — 7 — », sur toutes les pages sauf la page de titre.
- **Coupures** : un nom et sa réplique ne sont **jamais séparés par un saut de page** (pas de nom seul en bas de
  page) ; un titre de scène n'est jamais séparé de ce qui le suit ; pas de ligne seule d'une réplique en haut ou en
  bas de page. Une longue réplique peut continuer sur la page suivante.

Les styles du § 6 traduisent ces règles. Les valeurs ont été réglées sur un essai réel : gardez-les, sauf si une
comparaison avec la maquette montre un écart net.

## 5. Avant de composer

1. Lisez `avancement-mise-en-page.md` s'il existe : une séance précédente a peut-être déjà fait une partie du travail
   (§ 7). Si `piece.designcraft` existe, ouvrez-le (`file.open {path}`) au lieu de tout refaire.
2. Les coordonnées sont en points ; une page A4 mesure 595 × 842 pt.
3. **Les polices** : la vérification se fait après la pose des styles (§ 6, étape 2), avec `font.list`. Une ligne
   `"missing": true` signifie que la police n'est pas installée : DesignCraft la remplace par une police sans
   empattement, qui ne convient pas. Dans ce cas, passez à Source Serif 4 :
   `font.replace {family: "EB Garamond", style: "Regular", toFamily: "Source Serif 4", toStyle: "Regular"}`, puis
   relancez `font.list` : plus aucune ligne ne doit dire `missing`. Notez le choix dans l'avancement, et dites-le à
   l'utilisateur à la fin (il peut installer EB Garamond, puis `font.replace` en sens inverse).

## 6. La composition, dans l'ordre

Lancez les commandes avec l'outil `batch` du MCP (plusieurs commandes à la suite) ou `execute` (une seule). Dans un
`batch`, un `$1` de remplacement s'écrit **`$$1`** (sinon il est pris pour le résultat d'une étape précédente) ;
`"$last.story"` désigne le `story` rendu par l'étape précédente.

**Étape 1 — le document.** Outil `new_document` : `{preset: "A4", facingPages: false, margins: 72,
primaryTextFrame: true, title: "<titre de la pièce>"}`. Puis `inspect_document` : notez l'`id` du cadre de texte de
la page 1 (`<text frame>`, aux limites `[72, 72, 523.3, 769.9]`).

**Étape 2 — les styles.** Un `batch` de ces commandes :

```
style.paragraph.create {"name":"Texte","para":{"align":"leftJustified","hyphenate":true},
  "chars":{"fontFamily":"EB Garamond","fontStyle":"Regular","size":12,"leading":{"kind":"points","value":15}}}
style.paragraph.create {"name":"REP","basedOn":"Texte","para":{"keepFirst":2,"keepLast":2}}
style.paragraph.create {"name":"NOM","basedOn":"Texte","para":{"align":"center","spaceBefore":13,"keepWithNext":2,
  "hyphenate":false},"chars":{"size":11,"tracking":100}}
style.paragraph.create {"name":"DIDA","basedOn":"Texte","para":{"align":"center","leftIndent":36,"rightIndent":36,
  "spaceBefore":10,"spaceAfter":4,"keepWithNext":1,"keepFirst":2,"keepLast":2,"hyphenate":false},
  "chars":{"fontStyle":"Italic"}}
style.paragraph.create {"name":"ACTE","basedOn":"Texte","para":{"align":"center","startParagraph":"nextPage",
  "spaceBefore":60,"spaceAfter":18,"keepWithNext":2,"hyphenate":false},"chars":{"size":15.5,"tracking":250}}
style.paragraph.create {"name":"SCENE","basedOn":"Texte","para":{"align":"center","spaceBefore":26,"spaceAfter":3,
  "keepWithNext":2,"hyphenate":false},"chars":{"capitalization":"smallCaps","tracking":120}}
style.paragraph.create {"name":"SCENEP","basedOn":"SCENE","para":{"startParagraph":"nextPage"}}
style.paragraph.create {"name":"PRESENTS","basedOn":"Texte","para":{"align":"center","spaceAfter":14,
  "keepWithNext":2,"hyphenate":false},"chars":{"size":10.5,"capitalization":"smallCaps"}}
style.paragraph.create {"name":"TITRE","basedOn":"Texte","para":{"align":"center","spaceBefore":220,
  "hyphenate":false},"chars":{"size":28,"leading":{"kind":"points","value":34}}}
style.paragraph.create {"name":"SOUSTITRE","basedOn":"Texte","para":{"align":"center","spaceBefore":18,
  "hyphenate":false},"chars":{"size":14,"fontStyle":"Italic"}}
style.paragraph.create {"name":"CREATION","basedOn":"Texte","para":{"align":"center","spaceBefore":60,
  "hyphenate":false},"chars":{"size":11,"fontStyle":"Italic"}}
style.paragraph.create {"name":"DEDICACE","basedOn":"Texte","para":{"align":"center","spaceBefore":30,
  "hyphenate":false},"chars":{"size":11,"fontStyle":"Italic"}}
style.paragraph.create {"name":"PERSOTITRE","basedOn":"Texte","para":{"align":"center","startParagraph":"nextPage",
  "spaceBefore":60,"spaceAfter":30,"hyphenate":false},"chars":{"size":15.5,"tracking":250}}
style.paragraph.create {"name":"PERSO","basedOn":"Texte","para":{"align":"center","spaceAfter":6,"hyphenate":false}}
style.paragraph.create {"name":"LIEU","basedOn":"Texte","para":{"align":"center","spaceBefore":30,"hyphenate":false},
  "chars":{"fontStyle":"Italic"}}
style.paragraph.create {"name":"FOLIO","basedOn":"Texte","para":{"align":"center","hyphenate":false},
  "chars":{"size":10}}
style.character.create {"name":"Nom-perso","chars":{"tracking":100}}
style.character.create {"name":"Jeu","chars":{"fontStyle":"Italic"}}
```

`startParagraph: "nextPage"` fait commencer chaque acte, chaque scène `SCENEP` et la page des personnages en haut
d'une nouvelle page.
`keepWithNext` garde le nom avec sa réplique, le titre de scène avec ce qui le suit ; `keepFirst` / `keepLast`
empêchent une ligne seule de réplique en bas ou en haut de page.

**Étape 3 — le numéro de page, sur la page type.** Le cadre se crée **sur la page type** (`spread` de type
`parent`) ; `layout.parents.edit` ne suffit pas, le cadre irait sur la page 1. Le `#` devient le numéro automatique
par un chercher-remplacer en mode motif, `~#` :

```
frame.create {"spread":{"kind":"parent","index":0},"rect":[72,790,523,808],"content":"text","text":"— # —"}
find.change {"find":"#","change":"~#","grep":true,"scope":"story","story":"$last.story","paraStyle":"FOLIO"}
text.exitToFrame {}
edit.deselectAll {}
```

Les deux dernières commandes sont **indispensables** : tant que le curseur de texte reste dans le folio, le
placement de l'étape 4 y verserait toute la pièce.

**Étape 4 — placer le texte.** `file.place {"path": "<chemin complet de mise-en-page.txt>", "frame": <id du cadre
de la page 1>, "autoflow": true}`. La réponse doit dire `"overset": false` ; `pagesAdded` donne le nombre de pages
ajoutées. Le texte s'enchaîne tout seul de page en page, et des pages s'ajoutent quand il s'allonge.

**Étape 5 — les styles par balise.** Un `batch` : une commande par balise, **dans cet ordre**, puis les deux
marques ⟦ ⟧ (d'abord dans les lignes PERSO, puis partout ailleurs) :

```
find.change {"find":"^@@TITRE@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"TITRE"}
find.change {"find":"^@@SOUSTITRE@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"SOUSTITRE"}
find.change {"find":"^@@CREATION@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"CREATION"}
find.change {"find":"^@@DEDICACE@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"DEDICACE"}
find.change {"find":"^@@PERSOTITRE@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"PERSOTITRE"}
find.change {"find":"^@@PERSO@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"PERSO"}
find.change {"find":"^@@LIEU@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"LIEU"}
find.change {"find":"^@@ACTE@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"ACTE"}
find.change {"find":"^@@SCENE@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"SCENE"}
find.change {"find":"^@@SCENEP@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"SCENEP"}
find.change {"find":"^@@PRESENTS@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"PRESENTS"}
find.change {"find":"^@@DIDA@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"DIDA"}
find.change {"find":"^@@NOM@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"NOM"}
find.change {"find":"^@@REP@@ (.+)$","change":"$$1","grep":true,"scope":"document","paraStyle":"REP"}
find.change {"find":"⟦([^⟧]+)⟧","change":"$$1","grep":true,"scope":"document","findFormat":{"paraStyle":"PERSO"},
  "charStyle":"Nom-perso"}
find.change {"find":"⟦([^⟧]+)⟧","change":"$$1","grep":true,"scope":"document","charStyle":"Jeu"}
find.find {"find":"@@|⟦|⟧","grep":true,"scope":"document"}
layout.pages.applyParent {"pages":[0],"parent":null}
```

Chaque `find.change` rend un `count` : comparez-le au nombre de lignes de cette balise dans `mise-en-page.txt`
(par exemple autant de NOM que de REP ; SCENE et SCENEP ensemble, autant que de scènes). Le `find.find` final doit rendre une liste **vide** : plus aucune balise ni
marque dans le texte. `layout.pages.applyParent` retire la page type de la page de titre : elle n'a pas de numéro.

**Étape 6 — les polices.** `font.list` (§ 5, point 3).

**Étape 7 — vérifier un acte à l'œil.** `render_page {page: <index>}` (pages comptées depuis 0) sur la page de
titre, la page des personnages, la première page de l'acte I, puis deux ou trois pages de répliques. Comparez à
`maquette.html` : acte en haut de page, numéro « — 3 — » centré en bas, noms centrés, didascalies en italique,
répliques justifiées. Corrigez un écart net par `style.paragraph.edit {name, para, chars}` (même forme que
`style.paragraph.create`) : tout le texte du style suit. Notez dans l'avancement que l'acte I est vérifié.

**Étape 8 — le reste.** Regardez **chaque page** avec `render_page` (une échelle de 0,55 suffit pour juger les
coupures) et notez dans l'avancement, page par page, ce qui cloche (§ 8). Regardez surtout le bas de chaque page :
aucun nom ne doit y rester sans le début de sa réplique. Le blanc en bas d'une page qui précède une nouvelle scène
est voulu : ne le signalez pas. Signalez en revanche une page qui ne porte que la fin d'une scène, quelques lignes. Ne bricolez pas une page à la main : un
défaut qui revient se corrige dans le style ; un défaut isolé se note pour l'utilisateur.

**Étape 9 — enregistrer et exporter.**

```
file.save {"path":"<dossier de travail>/piece.designcraft"}
file.exportPdf {"path":"<dossier de travail>/piece.pdf"}
```

Enregistrez aussi après les étapes 5 et 7 : une séance interrompue reprend du document enregistré.

## 7. La reprise

Tenez `avancement-mise-en-page.md` à jour après chaque étape du § 6. Une session interrompue, ou une autre IA,
reprend à partir de ce fichier et de `piece.designcraft`, sans refaire ce qui est fait. Forme :

```
# Avancement — séance de mise en page

## Fait
- étapes 1 à 5 : document, styles, folio, texte placé (14 pages), balises remplacées (find.find vide)
- police : Source Serif 4 (EB Garamond absente)
- acte I vérifié contre la maquette

## Prochaine étape
- étape 8 : pages 9 à 14

## Réglages changés
- DIDA : spaceBefore 10 → 12 (didascalies trop serrées sous les répliques)

## À retoucher à la main
- page 8 : seulement les deux dernières lignes de la scène 4
```

## 8. Ce que vous ne faites pas, et la fin

- Vous ne changez pas le texte. Une faute, une réplique qui semble mal attribuée : notez-la sous « À retoucher à la
  main » avec sa page ; l'utilisateur corrige `script.txt`, relance
  `.\.venv\Scripts\python -m cnews_tts theatre epreuve <nom>`, et la mise en page se refait depuis l'étape 1 (les
  commandes sont les mêmes : quelques minutes).
- Vous ne déplacez pas de texte à la main d'une page à l'autre et ne forcez pas de saut de page : DesignCraft
  recompose tout à chaque changement, et une retouche manuelle serait perdue ou en décalerait d'autres.

**La fin.**

1. Enregistrez le document et exportez le PDF (étape 9).
2. Notez dans l'avancement que la séance est terminée.
3. Rendez la main à l'utilisateur avec : le nombre de pages, la police employée, le nom du PDF (`piece.pdf`) et du
   document (`piece.designcraft`, à ouvrir dans DesignCraft pour retoucher), et **la liste à retoucher à la main** :
   pages qui ne portent que quelques lignes de fin de scène, coupures malheureuses, fautes repérées. Rappelez que le titre de la page de titre est
   celui de `script.txt` (`TITRE:`) : s'il est encore le nom du fichier vidéo, c'est à l'utilisateur de l'écrire.
