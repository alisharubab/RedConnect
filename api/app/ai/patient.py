"""Patient card fields from a labelled message (Name, Age, Case, Attendant Contact). Deterministic code, no LLM.

Medical wording stays careful: the case is copied as the sender wrote it, never interpreted, and the whole card is
shown to a donor only after that donor accepts (the same rule as phone numbers, BR-08).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.privacy import normalize_phone

# label (lower case) -> field. "blood group required: any" is left to the blood group code, which never guesses.
_LABELS = {
    "patient name": "name", "name": "name", "age": "age",
    "case": "condition", "condition": "condition", "diagnosis": "condition", "disease": "condition",
    "attendent contact": "contact", "attendent phone": "contact", "attendant mobile": "contact", "attendant no": "contact",
    "bags required": "_skip", "bags needed": "_skip", "bags": "_skip", "units": "_skip", "quantity": "_skip",
    "needed by": "_skip", "required by": "_skip", "date and time": "_skip", "time": "_skip", "date": "_skip",
    "attendant contact": "contact", "attendant phone": "contact", "attendant number": "contact", "contact": "contact",
    "blood group required": "_skip", "blood group": "_skip", "blood": "_skip", "hospital": "_skip",
}
_LABEL_RX = re.compile(
    r"(?<![A-Za-z])(" + "|".join(sorted((re.escape(k) for k in _LABELS), key=len, reverse=True)) + r")\s*:", re.I)
MAX_NAME, MAX_CONDITION, MAX_AGE = 80, 120, 120


@dataclass
class PatientCard:
    name: str | None = None
    age: int | None = None
    condition: str | None = None
    attendant_phone: str | None = None

    @property
    def any(self) -> bool:
        return any((self.name, self.age is not None, self.condition))


def parse_card(text: str) -> PatientCard:
    """Read `Label: value` pairs. A value runs to the next known label or the end of the line."""
    card = PatientCard()
    marks = list(_LABEL_RX.finditer(text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        value = text[m.end():end].split("\n", 1)[0].strip(" \t,;.-")
        if not value:
            continue
        field = _LABELS[m.group(1).lower()]
        if field == "name" and card.name is None:
            card.name = value[:MAX_NAME]
        elif field == "age" and card.age is None:
            digits = re.match(r"\d{1,3}", value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")))
            if digits and 0 < int(digits.group()) <= MAX_AGE:
                card.age = int(digits.group())
        elif field == "condition" and card.condition is None:
            card.condition = value[:MAX_CONDITION]
        elif field == "contact" and card.attendant_phone is None:
            card.attendant_phone = normalize_phone(value)
    return card
