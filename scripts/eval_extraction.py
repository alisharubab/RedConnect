"""Run the extraction evaluation and print per-field accuracy plus a blood group confusion table.

    cd api && .venv/Scripts/python ../scripts/eval_extraction.py

Runs the rules path (the guaranteed fallback). Numbers from this script are the ones to quote in the
pitch, so add every failure you meet in testing to api/tests/data/gen_cases.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))
sys.stdout.reconfigure(encoding="utf-8")

from app.ai.evaluation import evaluate, format_report, load_cases  # noqa: E402
from app.hospitals.index import get_index  # noqa: E402

if __name__ == "__main__":
    report = evaluate(load_cases(), get_index())
    print(format_report(report))
    sys.exit(0 if report.meets_targets() else 1)
