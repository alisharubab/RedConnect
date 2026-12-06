"""Shortage grid and recommendation lines (FR-1002, FR-1004). Pure functions over counts, tested without a database.

A cell's target is the bench of donors we want there: at least `min_bench`, or `donors_per_unit` per bag requested
in the window if that is more. Scarcity runs from 0 (target met) to 1 (nobody available). The recommendation lines
are built from these same numbers, so they cannot say anything the grid does not.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Cell:
    area: str
    city: str
    group: str
    donors: int
    units: int
    target: int

    @property
    def scarcity(self) -> float:
        return round(max(0.0, 1 - self.donors / self.target), 2) if self.target else 0.0

    @property
    def shortfall(self) -> int:
        return max(0, self.target - self.donors)


_SECTOR = re.compile(r"^([A-Z])-\d+")


def zone_of(name: str, city: str) -> str:
    """Donor areas are too many for a grid (84). Islamabad sectors fold into their letter, Rawalpindi into one row."""
    m = _SECTOR.match(name)
    if city == "Islamabad":
        return f"{m.group(1)} sectors" if m else "Islamabad, other"
    return city


def target_for(units: int, min_bench: int, donors_per_unit: int) -> int:
    return max(min_bench, units * donors_per_unit)


def recommendations(cells: list[Cell], limit: int) -> list[str]:
    """Biggest shortfall per city and group first. "O- donors are scarce in Rawalpindi: invite 8 more."."""
    short: dict[tuple[str, str], int] = {}
    for c in cells:
        if c.shortfall:
            short[(c.city, c.group)] = short.get((c.city, c.group), 0) + c.shortfall
    ranked = sorted(short.items(), key=lambda kv: (-kv[1], kv[0]))
    return [f"{g} donors are scarce in {city}: invite {n} more." for (city, g), n in ranked[:limit]]


def scarcity_level(s: float) -> int:
    """0 to 4, for the colour steps."""
    return min(4, math.ceil(s * 4)) if s > 0 else 0
