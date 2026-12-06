"""Builds docs/URDU-PROOFREADING.md: every Urdu string the app shows, next to its English, for a native speaker to check.

    cd api && .venv/Scripts/python ../scripts/gen_urdu_sheet.py
"""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
sys.stdout.reconfigure(encoding="utf-8")

from app.ai.extraction import _FOLLOW_UPS  # noqa: E402
from app.channels.messages import C  # noqa: E402

ARABIC = re.compile("[؀-ۿ]")
PAIR = re.compile(r'^\s*"([^"]+)":\s*"((?:[^"\\]|\\.)*)",?\s*$', re.M)
PIPE = "\\|"

src = (ROOT / "web/src/lib/i18n.tsx").read_text(encoding="utf-8")
en_block = src[src.index("const en = {"): src.index("export type Key")]
ur_block = src[src.index("const ur: Record<Key, string> = {"):]
unq = lambda s: s.replace('\\"', '"')  # noqa: E731
en = {k: unq(v) for k, v in PAIR.findall(en_block)}
ur = {k: unq(v) for k, v in PAIR.findall(ur_block)}

out: list[str] = [
    "# Urdu proofreading sheet\n",
    "How to use: read the Urdu column. Reply with the row number and either OK or your corrected wording. "
    "Words in {braces} are filled in by the app (a name, a time, a number): keep them as written, but you may move them within the sentence.\n",
    "Rules the app follows: short sentences, polite but plain, no exclamation marks, no emoji. Medical wording is careful: the app only "
    "does a pre-check and the blood bank decides. Numbers are western digits (0-9). Blood groups stay as O+, A-, AB+ and so on.\n",
    "Please also tell me if a word sounds like a literal translation, too formal, or not what people in Islamabad and Rawalpindi would say.\n",
]
count = 0


def table(title: str, note: str, rows: list[tuple[str, str, str]]) -> None:
    global count
    out.append(f"\n## {title}\n")
    if note:
        out.append(note + "\n")
    out.append("| # | Key | English | Urdu | Your verdict |\n|---|---|---|---|---|")
    for key, e, u in rows:
        count += 1
        out.append(f"| {count} | `{key}` | {e.replace('|', PIPE)} | {u.replace('|', PIPE)} | |")


table("A. WhatsApp messages the app sends", "These arrive as chat messages, so they matter most.",
      [(k, v["en"], v["ur"]) for k, v in C.items() if "ur" in v and ARABIC.search(v["ur"])])
table("B. Follow-up questions when a request is incomplete", "Asked one at a time, on the website and on WhatsApp.",
      [(f"follow-up: {k}", v["en"], v["ur"]) for k, v in _FOLLOW_UPS.items()])

ui = [(k, en.get(k, ""), ur[k]) for k in ur if k in en]
used: set[str] = set()
for title, prefixes in [
    ("C. Website: navigation, home page, request form", ("nav.", "lang.", "home.", "req.", "urg.", "status.")),
    ("D. Website: tracking page", ("track.",)),
    ("E. Website: donor registration and profile", ("join.", "donor.")),
]:
    rows = [r for r in ui if r[0].startswith(prefixes) and r[0] not in used]
    used.update(r[0] for r in rows)
    if rows:
        table(title, "", rows)
rest = [r for r in ui if r[0] not in used]
if rest:
    table("F. Website: everything else", "", rest)

out.append(f"\nTotal: {count} Urdu strings.\n")
(ROOT / "docs/URDU-PROOFREADING.md").write_text("\n".join(out), encoding="utf-8")
print(count)
