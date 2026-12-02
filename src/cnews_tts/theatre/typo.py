"""Typographie française pour l'impression (le fichier script.txt n'est jamais modifié)."""

import re

NBSP = " "  # espace insécable
NNBSP = " "  # espace fine insécable

_SPACES = f"[ {NBSP}{NNBSP}]*"
_STRAIGHT_QUOTES = re.compile(r'"([^"]*)"')
_OPEN = re.compile(rf"«{_SPACES}")
_CLOSE = re.compile(rf"{_SPACES}»")
_HIGH_PUNCT = re.compile(rf"([^\s;!?:]){_SPACES}([;!?])")
_COLON = re.compile(rf"([^\s;!?:])({_SPACES}):(?=(.?))", re.S)


def _colon(m: re.Match) -> str:
    before, spaces, after = m.group(1), m.group(2), m.group(3)
    if before.isdigit() and not spaces and after.isdigit():
        return m.group(0)  # une heure : 12:30
    return f"{before}{NBSP}:"


def french_typo(text: str) -> str:
    """Apostrophes et guillemets typographiques, espaces insécables avant ; : ! ? et dans « », points de
    suspension, tirets longs. Idempotente."""
    text = text.replace("'", "’").replace("...", "…").replace(" - ", " — ")
    text = _STRAIGHT_QUOTES.sub(r"«\1»", text)
    text = _OPEN.sub(f"«{NBSP}", text)
    text = _CLOSE.sub(f"{NBSP}»", text)
    text = _HIGH_PUNCT.sub(rf"\1{NNBSP}\2", text)
    return _COLON.sub(_colon, text)


_ROMAN = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
          (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))


def roman(n: int) -> str:
    out = []
    for value, letters in _ROMAN:
        count, n = divmod(n, value)
        out.append(letters * count)
    return "".join(out)


def act_title(n: int) -> str:
    """1 → « ACTE PREMIER », 2 → « ACTE II »…"""
    return "ACTE PREMIER" if n == 1 else f"ACTE {roman(n)}"
