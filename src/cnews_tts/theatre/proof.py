"""Sorties de « theatre epreuve » : le texte balisé pour la mise en page et l'épreuve HTML de relecture."""

import html
import math
import re

from cnews_tts.theatre.model import format_clock
from cnews_tts.theatre.playscript import Direction, Play, SceneBlock, Speech
from cnews_tts.theatre.typo import act_title, french_typo

_UNNAMED = re.compile(r"^V\d+$")  # voix encore sans nom

# Estimation de la hauteur imprimée d'une scène, en lignes de 15 pt. Page A4, marges de 72 pt, EB Garamond 12 pt
# sur 15 pt : environ 46 lignes par page. Environ 92 caractères par ligne de réplique, 75 par didascalie (plus étroite).
LINE_HEIGHT_PT = 15
PAGE_LINES = 46
REPLY_CHARS_PER_LINE = 92
DIRECTION_CHARS_PER_LINE = 75
PRESENT_LINES = 1 + 14 / 15  # une ligne de présents, plus son espace après
DIRECTION_SPACE = 14 / 15  # espace après une didascalie
SPEAKER_LINES = 1 + 13 / 15  # nom du personnage, plus son espace après
SHORT_SCENE_LINES = 23  # une demi-page : en dessous, la scène ne force pas de nouvelle page


def _clean(text: str) -> str:
    """Texte sans les marques réservées au balisage (⟦ ⟧ @@), typographie française appliquée."""
    text = text.replace("⟦", "").replace("⟧", "")
    while "@@" in text:
        text = text.replace("@@", "")
    return french_typo(text)


def numbered(play: Play):
    """(titre d'acte ou None, [(numéro de scène ou None, scène)]) ; une scène vide n'a pas de numéro."""
    act_number = 0
    for act in play.acts:
        title = None
        if not act.implicit:
            act_number += 1
            title = act_title(act_number)
        scenes, n = [], 0
        for scene in act.scenes:
            if scene.items:
                n += 1
                scenes.append((n, scene))
            else:
                scenes.append((None, scene))
        yield title, scenes


def scene_lines(scene: SceneBlock) -> float:
    """Hauteur imprimée estimée de la scène, en lignes de 15 pt, sans la ligne du titre « Scène N »."""
    total = PRESENT_LINES if scene.present else 0.0
    for item in scene.items:
        if isinstance(item, Direction):
            total += math.ceil(len(_clean(item.text)) / DIRECTION_CHARS_PER_LINE) + DIRECTION_SPACE
        else:
            cue = f"({_clean(item.cue)}) " if item.cue else ""
            total += SPEAKER_LINES + math.ceil(len(cue + _clean(item.text)) / REPLY_CHARS_PER_LINE)
    return total


def layout_text(play: Play) -> str:
    """Texte balisé mise-en-page.txt : un paragraphe par ligne, précédé de @@BALISE@@.

    Une scène commence en haut d'une page (@@SCENEP@@) sauf juste après un acte ou en tête du texte (@@SCENE@@),
    ou si elle est courte (moins d'une demi-page) ; la première scène de la pièce suit toujours une page à part.
    """
    out = []

    def tag(name: str, text: str) -> None:
        out.append(f"@@{name}@@ {text}")

    for name, value in (("TITRE", play.title), ("SOUSTITRE", play.subtitle), ("CREATION", play.creation),
                        ("DEDICACE", play.dedication)):
        if value:
            tag(name, _clean(value))
    if play.characters or play.place:
        tag("PERSOTITRE", "PERSONNAGES")
        for name, about in play.characters:
            tag("PERSO", f"⟦{_clean(name)}⟧" + (f", {_clean(about)}" if about else ""))
        if play.place:
            tag("LIEU", _clean(play.place))
    first_scene = True
    for title, scenes in numbered(play):
        if title:
            tag("ACTE", title)
        for n, scene in scenes:
            if n is None:
                continue
            if (out and not out[-1].startswith("@@ACTE@@ ")
                    and (first_scene or scene_lines(scene) >= SHORT_SCENE_LINES)):
                tag("SCENEP", f"Scène {n}")
            else:
                tag("SCENE", f"Scène {n}")
            first_scene = False
            if scene.present:
                tag("PRESENTS", _clean(scene.present))
            for item in scene.items:
                if isinstance(item, Direction):
                    tag("DIDA", _clean(item.text))
                else:
                    tag("NOM", _clean(item.name))
                    cue = f"⟦({_clean(item.cue)})⟧ " if item.cue else ""
                    tag("REP", cue + _clean(item.text))
    return "\n".join(out) + "\n"


_STYLE = """
body { font-family: Georgia, 'Times New Roman', serif; max-width: 52em; margin: 2em auto; padding: 0 1em;
       color: #222; line-height: 1.45; }
.ligne { display: grid; grid-template-columns: 9em 1fr; gap: 1em; }
.marge { font: 12px/1.6 monospace; color: #888; text-align: right; }
.titre { text-align: center; } h1, h2 { text-align: center; letter-spacing: .15em; }
h2 { page-break-before: always; margin-top: 2em; }
h3 { text-align: center; font-variant: small-caps; margin: 1.5em 0 .2em; }
.presents { text-align: center; font-variant: small-caps; font-size: .9em; }
.dida { font-style: italic; text-align: center; margin: .6em 4em; }
.nom { text-align: center; font-variant: small-caps; margin-top: .8em; }
.texte { text-align: justify; } .jeu { font-style: italic; }
.anonyme { background: #ffe08a; padding: 0 .2em; }
.douteux { border-left: 4px solid #d9534f; background: #fdecea; }
.douteux .marge b { color: #d9534f; }
.vide { color: #999; font-style: italic; text-align: center; }
.aide { font-family: sans-serif; font-size: 13px; color: #555; border: 1px solid #ddd; padding: .5em 1em; }
@media print { .aide { display: none; } }
"""


def _row(margin: str, body: str, css: str = "") -> str:
    cls = f"ligne {css}".strip()
    return f'<div class="{cls}"><div class="marge">{margin}</div><div>{body}</div></div>'


def _scene_html(n: int | None, scene: SceneBlock) -> list[str]:
    esc = html.escape
    clock = format_clock(scene.start) if scene.start is not None else ""
    if n is None:
        return [_row(clock, '<p class="vide">scène sans réplique (omise à l\'impression)</p>')]
    out = [_row(clock, f"<h3>Scène {n}</h3>")]
    if scene.present:
        out.append(_row("", f'<p class="presents">{esc(french_typo(scene.present))}</p>'))
    for item in scene.items:
        if isinstance(item, Direction):
            out.append(_row("", f'<p class="dida">{esc(french_typo(item.text))}</p>'))
            continue
        name = esc(french_typo(item.name))
        if _UNNAMED.match(item.name):
            name = f'<span class="anonyme">{name}</span>'
        cue = f'<span class="jeu">({esc(french_typo(item.cue))})</span> ' if item.cue else ""
        margin = esc("+".join(item.voices)) + ("<br><b>douteux</b>" if item.doubtful else "")
        body = f'<p class="nom">{name}</p><p class="texte">{cue}{esc(french_typo(item.text))}</p>'
        out.append(_row(margin, body, "douteux" if item.doubtful else ""))
    return out


def proof_html(play: Play) -> str:
    """Épreuve de relecture : la pièce numérotée comme à l'impression, avec en marge l'heure de chaque scène, les
    voix d'origine de chaque réplique et les répliques douteuses ; les voix sans nom sont surlignées."""
    esc = html.escape
    parts = ["<!DOCTYPE html>", '<html lang="fr"><head><meta charset="utf-8">',
             f"<title>Épreuve — {esc(play.title)}</title><style>{_STYLE}</style></head><body>",
             '<p class="aide">Épreuve de relecture, pas l\'objet final. Marge : heure de la scène dans la vidéo, '
             'voix d\'origine de chaque réplique ; <span class="anonyme">V07</span> = voix sans nom ; '
             'filet rouge = réplique douteuse (à vérifier en écoutant).</p>']
    for text, css in ((play.title, "h1"), (play.subtitle, "p"), (play.creation, "p"), (play.dedication, "p")):
        if text:
            parts.append(f'<{css} class="titre">{esc(french_typo(text))}</{css}>')
    if play.characters or play.place:
        parts.append("<h2>PERSONNAGES</h2>")
        for name, about in play.characters:
            parts.append(f'<p class="titre"><span class="nom">{esc(french_typo(name))}</span>'
                         + (f", {esc(french_typo(about))}" if about else "") + "</p>")
        if play.place:
            parts.append(f'<p class="titre">{esc(french_typo(play.place))}</p>')
    for title, scenes in numbered(play):
        if title:
            parts.append(f"<h2>{title}</h2>")
        for n, scene in scenes:
            parts += _scene_html(n, scene)
    parts.append("</body></html>\n")
    return "\n".join(parts)
