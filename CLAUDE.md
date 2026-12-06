# Red Connect: project guide for Claude Code

Red Connect (ریڈ کنیکٹ) is a blood donation and emergency response platform for Islamabad and Rawalpindi. Someone who needs blood describes the need in one message (web or WhatsApp, in Urdu, Roman Urdu or English). The system reads it, finds eligible nearby donors, contacts them, tracks who confirms, and replaces anyone who drops out.

We are building this for an AI hackathon. **Deadline: 8 December 2026.** Everything below is shaped by that: a tight, working slice beats a wide, broken one.

## Read these first, in order

1. `docs/01-PROJECT-BRIEF.md` – why, scope tiers, demo script
2. `docs/02-FRD.md` – what the system does (requirement IDs like FR-201)
3. `docs/03-TRD.md` – how it is built (stack, data model, APIs, AI pipelines, WhatsApp)
4. `docs/04-UI-UX.md` – how it looks and behaves. **Binding.** Do not improvise visuals.
5. `docs/05-BUILD-PLAN.md` – the order to build things in, with definitions of done

When two documents disagree, the FRD wins on behaviour, the TRD wins on technology, and the UI/UX doc wins on anything visual.

## Stack (details in the TRD)

- `web/`: Next.js (App Router) + TypeScript + Tailwind, MapLibre for maps
- `api/`: FastAPI (Python 3.11+), SQLAlchemy 2, Pydantic v2
- Postgres (Supabase or Neon in the cloud, Docker locally)
- LLM through one provider wrapper (`api/app/ai/llm.py`), model names from env
- WhatsApp Cloud API through a channel adapter, with a simulated channel as the default

## Rules that are not negotiable

1. **The LLM reads and writes. Code decides.** Blood-group compatibility, donor eligibility, ranking and escalation timing are deterministic code with unit tests. The LLM extracts fields from messages, writes replies and explanations, and picks between actions the planner already approved. It never decides whether someone may donate.
2. **Every outside channel sits behind an adapter.** `ChannelAdapter` has `WebChannel`, `WhatsAppChannel` and `SimulatedChannel`. The app must run end to end with `CHANNEL=simulated` and no WhatsApp credentials. The demo falls back to this if Meta misbehaves.
3. **Donor phone numbers stay hidden** until that donor taps "I can donate" on that request. Never put raw phone numbers in list endpoints, logs or the admin UI before that point.
4. **No real patient or donor data.** All seed data is synthetic. Anything synthetic that appears in the UI (forecast chart, demo donors) is labelled as sample data.
5. **If the LLM call fails or times out, the flow continues** with a rules-based fallback (regex extraction, default escalation). Never block a blood request on an API error.
6. **Medical wording is careful.** The pre-screen chat and eligibility text say "this is a pre-check, the blood bank decides". No diagnoses, no dosing, no health advice beyond the eligibility rules in the FRD.
7. **Follow `docs/04-UI-UX.md` to the letter.** No sparkle or wand icons, no purple gradients, no emoji as icons, no "AI-powered" badges, no robot avatars, no Inter, no three-identical-cards layouts, no stock imagery. Run the slop audit in section 13 of that document before calling any screen done.
8. **Configuration lives in env vars and one `config/rules.yaml`** (radii, intervals, wave timings, scoring weights). No magic numbers in code.
9. **Secrets never get committed.** Keep `.env.example` current instead.

## Working agreements

- Build in the order of `docs/05-BUILD-PLAN.md`. Finish a vertical slice (API + UI + test) before starting the next one.
- Each requirement you finish: tick it in the build plan and note the requirement IDs in the commit message.
- Write tests for: compatibility, eligibility, matching score, escalation planner, extraction fallback. Everything else gets a smoke test through `scripts/demo_flow.py`.
- Python: type hints, `ruff`, Pydantic models for every request, response and LLM output. TypeScript: `strict`, no `any`.
- Keep commits small. Prefer boring, readable code over clever code.
- If a requirement is unclear or looks wrong, say so and propose a fix. Do not silently invent features, and do not silently drop requirements.
- Priority tags: **P0** must work in the demo, **P1** build if P0 is done, **P2** only if time is left. Never start a P1 while a P0 is broken.

## Commands

Windows without `make`: `powershell -File scripts/tasks.ps1 <setup|api|web|seed|test|lint|hospitals>`.

```
make dev        # web + api, simulated channel (SQLite by default; docker compose up -d db for Postgres)
make seed       # synthetic donors, hospitals, sample requests (python -m app.seed [--reset])
make test       # api unit tests
make demo       # runs scripts/demo_flow.py against a running API, the full happy path in the terminal
python scripts/eval_extraction.py   # extraction accuracy table (run from api/ with the venv)
python scripts/build_hospitals.py   # rebuild data/hospitals.json from cached OSM data
python scripts/build_areas.py       # rebuild data/areas.json (donor area picker)
```

Local coordinator login comes from `ADMIN_EMAIL` / `ADMIN_PASSWORD` in `.env` (created on first start).
The web app proxies `/api/v1/*` to the API (`API_INTERNAL_URL`, default `http://127.0.0.1:8000`).

## Repo layout

```
redconnect/
  CLAUDE.md
  docs/            # the five documents above
  assets/          # logo.svg, logo-mark.svg
  config/rules.yaml
  web/             # Next.js app
  api/             # FastAPI app (app/, tests/)
  scripts/         # seed.py, demo_flow.py, eval_extraction.py
  .env.example
```
