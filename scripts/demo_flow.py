"""Happy path in the terminal: a Roman Urdu message becomes a confirmed request with ranked donors.

    cd api && .venv/Scripts/python ../scripts/demo_flow.py [--api http://127.0.0.1:8000]

Needs the API running (`scripts/tasks.ps1 api`) and seeded data (`scripts/tasks.ps1 seed`).
Exits non-zero if any step fails, so it doubles as the smoke test.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))
sys.stdout.reconfigure(encoding="utf-8")

MESSAGE = "PIMS mein kal subah tak 2 bag O+ chahiye, surgery hai"
PHONE_RE = re.compile(r"(?<![\w+])(?:\+?92\s?3\d{2}\s?\d{7}|03\d{2}[\s-]?\d{7})(?!\w)")  # not inside a hex id


def step(n: int, text: str) -> None:
    print(f"\n[{n}] {text}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://127.0.0.1:8000")
    ap.add_argument("--email", default="coordinator@redconnect.local")
    ap.add_argument("--password", default="change-me-too")
    args = ap.parse_args()
    base = args.api.rstrip("/") + "/api/v1"

    with httpx.Client(base_url=base, timeout=30) as c:
        step(1, "health")
        h = c.get("/health").json()
        print(f"  db={h['db']} llm={h['llm']} channel={h['channel']} hospitals={h['hospitals']}")
        assert h["db"] == "ok"

        step(2, f"requester writes: {MESSAGE!r}")
        u = c.post("/requests/draft", json={"text": MESSAGE, "contact_phone": "0312 0000001"}).json()
        hosp = u["hospital"]["hospital"] if u["hospital"] else None
        print(f"  blood group {u['blood_group']['value']} (from {u['blood_group']['source']!r})")
        print(f"  bags {u['units']['value']}, hospital {hosp and hosp['name']} ({hosp and hosp['city']})")
        print(f"  urgency {u['urgency']}: {u['urgency_reason']}   fallback={u['used_fallback']}")
        assert u["can_confirm"], "draft should be confirmable"

        step(3, "requester confirms")
        conf = c.post(f"/requests/draft/{u['draft_id']}/confirm", json={"share_requester_phone": False}).json()
        print(f"  code {conf['code']}  tracking {conf['tracking_url']}")

        step(4, "public tracking page data")
        t = c.get(f"/requests/track/{conf['code']}").json()
        print(f"  {t['units_covered']} of {t['units_needed']} bags covered, status {t['status']}")
        assert not PHONE_RE.search(str(t)), "tracking must not expose phones"

        step(5, "coordinator signs in and opens the request")
        r = c.post("/admin/login", json={"email": args.email, "password": args.password})
        r.raise_for_status()
        rows = c.get("/admin/requests").json()["requests"]
        mine = next(x for x in rows if x["code"] == conf["code"])
        d = c.get(f"/admin/requests/{mine['id']}").json()
        print(f"  {len(d['candidates'])} eligible donors in range; top five:")
        for cand in d["candidates"][:5]:
            print(f"   {cand['rank']}. {cand['name']:<18} {cand['blood_group']:<3} {cand['score']:>5.1f}  {cand['phone']}  {cand['reason']}")
        assert d["candidates"], "expected ranked donors"
        assert not PHONE_RE.search(str(d["candidates"])), "donor phones must stay masked"

        # ---- the same need over the simulated phones: offer, accept, number reveal, donation, closing
        REQ, DA, DB = "+923005559001", "+923005559002", "+923005559003"
        c.get("/sim/personas").raise_for_status()

        def say(phone: str, text: str = "", button: str | None = None) -> None:
            c.post("/sim/inbound", json={"phone": phone, "text": text, "button_id": button}).raise_for_status()

        def out(phone: str) -> list[dict]:
            return [m for m in c.get(f"/sim/outbox/{phone.lstrip('+')}").json()["messages"] if m["direction"] == "out"]

        def button(phone: str, prefix: str) -> str:
            for m in reversed(out(phone)):
                for b in m["body"].get("buttons", []):
                    if b["id"].startswith(prefix):
                        return b["id"]
            raise AssertionError(f"no {prefix} button for {phone}")

        step(6, "requester texts the simulated WhatsApp number and confirms with a button")
        say(REQ, "Emergency! PIMS mein abhi 1 bag O+ chahiye, accident hua hai")
        say(REQ, button=button(REQ, "draft:confirm:"))

        step(7, "the nearest demo donor gets an offer; the number is not in it")
        offer = next(m for m in reversed(out(DA)) if "offer:accept:" in str(m["body"]))
        assert not PHONE_RE.search(offer["body"]["text"]), "offer text must not carry a phone"
        print("  offer:", offer["body"]["text"][:100])

        step(8, "donor replies 'haan, 20 minute mein': requester gets the number, request is covered")
        say(DA, "haan, 20 minute mein")
        texts = [m["body"].get("text", "") for m in out(REQ)]
        assert any(DA in t for t in texts), "requester should now see the donor's number"
        done = button(REQ, "donation:done:")
        assert any(m["body"].get("purpose") == "offer_closed" for m in out(DB)), "other donors are thanked and released"

        step(9, "requester confirms the donation: bag filled, request closed")
        say(REQ, button=done)
        sim_code = next(t.split()[1] for t in reversed(texts) if t.startswith("Request ") and (" is open" in t or " khul gayi" in t))  # the newest one
        t2 = c.get(f"/requests/track/{sim_code}").json()
        print(f"  {t2['units_covered']} of {t2['units_needed']} bags, status {t2['status']}")
        assert t2["status"] == "fulfilled" and t2["units_covered"] == 1
        assert not PHONE_RE.search(str(t2)), "public tracking must not expose phones"

        step(10, "STOP from a donor ends messages (FR-510)")
        say(DB, "STOP")
        last = out(DB)[-1]["body"]["text"]
        assert "nahi aayenge" in last or "will not get more" in last

    print("\nOK")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (AssertionError, httpx.HTTPError) as exc:
        print(f"\nFAILED: {exc}")
        sys.exit(1)
