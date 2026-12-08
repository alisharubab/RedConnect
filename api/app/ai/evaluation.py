"""Extraction evaluation (TRD 7.5). Used by scripts/eval_extraction.py and by the pytest gate.

Targets from FR-202: blood group >= 95%, hospital >= 85%, units >= 85%, urgency >= 80%.
Only cases that carry an expectation for a field are scored on it.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.ai.extraction import Extraction, apply_assumptions, extract_with_rules
from app.config import Rules, get_rules
from app.hospitals.index import HospitalIndex

REFERENCE_NOW = datetime(2026, 12, 6, 14, 0, tzinfo=timezone(timedelta(hours=5)))  # Sunday, PKT
TARGETS = {"blood_group": 0.95, "hospital": 0.85, "units": 0.85, "urgency": 0.80, "intent": 0.90}
CASES_PATH = Path(__file__).resolve().parents[2] / "tests" / "data" / "extraction_cases.jsonl"


def load_cases(path: Path = CASES_PATH) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@dataclass
class Report:
    total: int = 0
    scored: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    correct: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    failures: list[str] = field(default_factory=list)
    confusion: Counter = field(default_factory=Counter)

    def accuracy(self, name: str) -> float:
        return self.correct[name] / self.scored[name] if self.scored[name] else 1.0

    def meets_targets(self) -> bool:
        return all(self.accuracy(k) >= v for k, v in TARGETS.items())


def _hospital_id(ex: Extraction, index: HospitalIndex) -> str | None:
    text = ex.hospital_text.value
    if text is None:
        return None
    m = index.find_in_text(text)
    return m.hospital.id if m else "unlisted"


def _score(rep: Report, name: str, ok: bool, case: dict[str, Any], got: Any, want: Any) -> None:
    rep.scored[name] += 1
    if ok:
        rep.correct[name] += 1
    else:
        rep.failures.append(f"#{case['id']} {name}: expected {want!r}, got {got!r}  |  {case['text']}")


def evaluate(cases: list[dict[str, Any]], index: HospitalIndex, rules: Rules | None = None) -> Report:
    rules = rules or get_rules()
    rep = Report(total=len(cases))
    for c in cases:
        e = c["expect"]
        ex = extract_with_rules(c["text"], REFERENCE_NOW, index, rules)

        _score(rep, "intent", ex.intent == e["intent"], c, ex.intent, e["intent"])
        if e["intent"] != "new_request":
            continue  # field expectations only apply to blood requests

        if "blood_group" in e:
            _score(rep, "blood_group", ex.blood_group.value == e["blood_group"], c, ex.blood_group.value, e["blood_group"])
            rep.confusion[(e["blood_group"] or "none", ex.blood_group.value or "none")] += 1
        if "hospital" in e:
            got = _hospital_id(ex, index)
            _score(rep, "hospital", got == e["hospital"], c, got, e["hospital"])
        if "units" in e:
            final = ex.model_copy(deep=True)
            apply_assumptions(final)  # an unstated count is asked once, then assumed 1 and flagged
            _score(rep, "units", final.units.value == e["units"], c, final.units.value, e["units"])
        if "urgency" in e:
            _score(rep, "urgency", ex.urgency == e["urgency"], c, ex.urgency, e["urgency"])
        if "component" in e:
            _score(rep, "component", ex.component.value == e["component"], c, ex.component.value, e["component"])
        _score(rep, "payment_flag", ex.mentions_payment == e["payment"], c, ex.mentions_payment, e["payment"])
        _score(rep, "recurring", ex.recurring == e["recurring"], c, ex.recurring, e["recurring"])
        if "needed_by_date" in e:
            got_dt = datetime.fromisoformat(ex.needed_by.value) if ex.needed_by.value else None
            ok = got_dt is not None and got_dt.date().isoformat() == e["needed_by_date"]
            if ok and "needed_by_hour" in e:
                ok = got_dt.hour == e["needed_by_hour"]
            _score(rep, "needed_by", ok, c, got_dt.isoformat() if got_dt else None, (e["needed_by_date"], e.get("needed_by_hour")))
        blocking = [k for k in ("blood_group", "hospital") if k in ex.missing]  # bags and time are asked too, but never block
        if e.get("asks") is not None or blocking:
            want = e.get("asks")
            got = blocking[0] if blocking else None
            _score(rep, "follow_up", got == want, c, got, want)
    return rep



def format_report(rep: Report) -> str:
    lines = [f"Extraction evaluation: {rep.total} cases, reference time {REFERENCE_NOW:%A %Y-%m-%d %H:%M} PKT", ""]
    lines.append(f"{'field':<14}{'correct':>9}{'of':>6}{'accuracy':>10}{'target':>9}")
    for name in ("blood_group", "hospital", "units", "urgency", "intent", "needed_by", "component", "payment_flag",
                 "recurring", "follow_up"):
        if not rep.scored[name]:
            continue
        tgt = f"{TARGETS[name]:.0%}" if name in TARGETS else "-"
        mark = "" if name not in TARGETS or rep.accuracy(name) >= TARGETS[name] else "   BELOW TARGET"
        lines.append(f"{name:<14}{rep.correct[name]:>9}{rep.scored[name]:>6}{rep.accuracy(name):>10.0%}{tgt:>9}{mark}")
    lines += ["", "Blood group confusion (expected -> got):"]
    for (want, got), n in sorted(rep.confusion.items()):
        lines.append(f"  {want:>5} -> {got:<5} {n}{'' if want == got else '   <-- wrong'}")
    if rep.failures:
        lines += ["", f"Failures ({len(rep.failures)}):", *[f"  {f}" for f in rep.failures]]
    return "\n".join(lines)
