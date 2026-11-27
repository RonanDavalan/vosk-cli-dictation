# src/cjk.py
#
# Écritures sans espace entre les mots (chinois). Pourquoi : Vosk rend ces
# langues mot à mot avec des espaces, et découpe les mêmes caractères
# différemment d'un énoncé à l'autre ; la frappe retire les espaces et la
# comparaison des phrases se fait caractère par caractère.

import re
import unicodedata

# Idéogrammes, ponctuation CJK et formes pleine chasse.
_IDEOGRAPH_RANGES = "\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0003ffff"
_MARK_RANGES = "\u2014\u2018-\u201d\u2026\u3000-\u303f\uff00-\uffef"

IDEOGRAPH = re.compile("[" + _IDEOGRAPH_RANGES + "]")
_UNSPACED = "[" + _IDEOGRAPH_RANGES + _MARK_RANGES + "]"
UNSPACED = re.compile(_UNSPACED)
_SPACES_AROUND = re.compile("(?<=" + _UNSPACED + ") +| +(?=" + _UNSPACED + ")")


def split_ideographs(text: str) -> str:
    """Chaque idéogramme devient un mot à lui seul."""
    return IDEOGRAPH.sub(lambda m: f" {m.group(0)} ", text)


def units(text: str) -> list:
    """Mots de `text`, les idéogrammes un à un."""
    return split_ideographs(text).split()


def join_unspaced(text: str) -> str:
    """Retire les espaces qui touchent un idéogramme ou un signe pleine
    chasse ; celles entre deux mots latins restent."""
    return _SPACES_AROUND.sub("", text)


def is_wide(char: str) -> bool:
    return unicodedata.east_asian_width(char) in ("W", "F")
