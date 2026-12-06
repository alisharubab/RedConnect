"""Text normalisation shared by hospital matching: Latin, Roman Urdu and Urdu script.

Works per token and keeps character offsets so a match can be shown back to the sender as the exact
phrase they wrote (FR-203).
"""

from __future__ import annotations

import re
import unicodedata

# Word characters plus Arabic-script combining marks (they are not \w, but they belong inside words).
TOKEN_RE = re.compile(r"[\wً-ٰٟۖ-ۭ]+", re.UNICODE)

_DIACRITICS = re.compile(r"[ً-ٰٟۖ-ۭ‌‍ـ]")
_DIGITS = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
_DIGITS.update({ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")})
_CHAR_MAP = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ۃ": "ہ", "ە": "ہ", "ۂ": "ہ", "أ": "ا", "إ": "ا", "ٱ": "ا"})

# Words that mean "hospital" in the ways people actually write them.
HOSPITAL_WORDS = {
    "hospital", "hospitals", "hosp", "hospt", "hsptl", "hospitl", "hospitel", "hospatal", "haspital",
    "haspatal", "aspatal", "aspataal", "hospital's",
    "ہسپتال", "ہاسپٹل", "ہاسپیٹل", "اسپتال", "ہسپتالوں", "ہاسپتال",
}
# Connecting words in English and Roman Urdu. They never start or end a hospital phrase.
CONNECTIVES = {
    "mein", "me", "main", "mai", "ke", "ka", "ki", "ko", "se", "par", "pe", "tak", "hai", "hain", "ho",
    "at", "in", "on", "of", "the", "and", "for", "to", "a", "an", "is", "ward", "emergency", "er",
    "میں", "کے", "کا", "کی", "کو", "سے", "پر", "تک", "ہے", "ہیں",
}
CITY_WORDS = {
    "rawalpindi": "rawalpindi", "pindi": "rawalpindi", "rwp": "rawalpindi", "rawalpindy": "rawalpindi",
    "راولپنڈی": "rawalpindi", "پنڈی": "rawalpindi",
    "islamabad": "islamabad", "isb": "islamabad", "isl": "islamabad", "اسلام": "islamabad", "اسلام_آباد": "islamabad",
}
# Two-token Urdu city name: handled by joining before lookup.
_URDU_ISLAMABAD = ("اسلام", "آباد")

# Spelling variants folded to one form before comparison.
_SPELLING = {
    "center": "centre", "centers": "centre", "centres": "centre", "intl": "international",
    "internatinal": "international", "kulsoom": "kulsum", "kulsm": "kulsum", "marouf": "maroof",
    "maruf": "maroof", "qaid": "quaid", "quaide": "quaid", "azim": "azam", "pimms": "pims", "benazeer": "benazir",
    "bhuto": "bhutto", "bhutoo": "bhutto", "shifaa": "shifa", "shefa": "shifa", "shifah": "shifa",
}


def fold_token(tok: str) -> str:
    """Lowercase, NFKC, Urdu variant letters and digits unified, diacritics removed."""
    t = unicodedata.normalize("NFKC", tok).lower()
    t = _DIACRITICS.sub("", t).translate(_CHAR_MAP).translate(_DIGITS)
    return _SPELLING.get(t, t)


def tokenize(text: str) -> list[tuple[str, int, int]]:
    """(folded token, start, end) with offsets into the original text."""
    out: list[tuple[str, int, int]] = []
    for m in TOKEN_RE.finditer(text):
        folded = fold_token(m.group())
        if folded:
            out.append((folded, m.start(), m.end()))
    return out


def is_hospital_word(tok: str) -> bool:
    return tok in HOSPITAL_WORDS or (len(tok) >= 4 and tok.startswith("hosp"))


def city_of(tok: str) -> str | None:
    return CITY_WORDS.get(tok)


def key_of(tokens: list[str]) -> str:
    """Comparison key: the phrase without hospital words, city names and connectives."""
    kept = [t for t in tokens if not is_hospital_word(t) and t not in CITY_WORDS and t not in CONNECTIVES]
    return " ".join(kept)


def key_of_text(text: str) -> str:
    return key_of([t for t, _, _ in tokenize(text)])
