# 05. Build plan

Deadline: **Tuesday 8 December 2026.** Today (when this was written) is Saturday 5 December, afternoon. The submission time on the 8th is not known: **find out now** and set the freeze time at least 3 hours before it.

Rules: finish vertical slices (API + UI + test). P0 before P1 before P2. Tick boxes as you go and write requirement IDs in commit messages.

## How to start with Claude Code

1. Create the folder, copy the unzipped files in (`CLAUDE.md`, `docs/`, `assets/`), `git init`, first commit.
2. Open Claude Code in the folder and paste:

```
Read CLAUDE.md and the five documents in docs/ in order. Then do Phase 0 from
docs/05-BUILD-PLAN.md. Show me the plan for the repo layout and the first commit
before writing code. Follow the UI/UX document exactly for any visual work.
```

3. For each later phase: "Do Phase N from docs/05-BUILD-PLAN.md. Tick the boxes you finish."

Two people can work in parallel from Phase 1: **A = API, AI, agent, WhatsApp**; **B = web app, design system, pitch**. Agree the API contract in the TRD (section 6) and use the mock LLM and simulated channel so neither blocks the other.

---

## Phase 0. Foundations (Saturday evening)

- [x] Monorepo layout from CLAUDE.md; `.env.example` from TRD section 4; `config/rules.yaml` from TRD appendix D
- [x] API skeleton: FastAPI app, config loader, DB models for all tables (TRD section 5), `create_all`, `/health`
- [x] Web skeleton: Next.js, Tailwind tokens from UI/UX sections 3 to 5, fonts via `next/font`, light theme, base layout with header and language toggle
- [x] `docker-compose` for Postgres; `make dev`, `make seed`, `make test`
- [x] `scripts/seed.py` (FR-107): hospitals (TRD appendix C), about 80 synthetic donors across Islamabad and Rawalpindi with varied groups, sex, last donation dates and reliability, a few sample past requests
- [x] LLM wrapper with `anthropic` and `mock` providers, `ai_traces` logging (TRD 7.1)
- [ ] Deploy the skeleton (web and API) so the webhook URL exists. `CHANNEL=simulated`
- [ ] **Start Meta WhatsApp setup now** (TRD 10.1): developer app, test number, allowlist the team's phones, set the webhook URL, submit the three templates for review (bonus, not a dependency)
- [ ] Ask for the submission time and the judging criteria; update `01-PROJECT-BRIEF.md`

Done when: `make dev` runs web and API, `/health` is green, seed works, skeleton is deployed.

## Phase 1. Request intake and matching (Sunday)

- [x] **FR-202, 203, 204** Extraction pipeline with schema, prompts and rules fallback; unit tests; `scripts/eval_extraction.py` with the first 13 cases and then grow to 30
- [x] **FR-206** Hospital fuzzy matching against the seeded list
- [x] **BR-01 to BR-04** `matching/compat.py`, `eligibility.py` with full tests
- [x] **FR-301 to 304** Matching hard filters and scoring, explanation strings, tests for ordering and determinism
- [x] **FR-201, 205, 207, 208** Web request flow: describe, understanding panel, confirm, tracking page (UI/UX 8.2, 8.3, 6.4, 6.2)
- [x] **FR-101, 103, 104, 105** Donor registration and profile on the web (UI/UX 8.4, 8.5) (offer history on the donor page waits for Phase 2 offers; join, availability, eligibility countdown, profile and delete are done)
- [x] **FR-508** Simulated channel and `/sim` phone page (TRD 10.6, UI/UX 8.11)
- [x] **FR-606** Coordinator login (basic), read-only board listing requests (UI/UX 8.9) (login and board done; the console shows ranked donors with masked phones, approve/hold actions are Phase 2)
- [x] Home page with the live board of request labels (UI/UX 8.1)

Done when: a typed Roman Urdu request becomes a confirmed request with a ranked donor list visible in the console, and the extraction eval prints accuracy at or near FR-202 targets.

## Phase 2. Coordination, WhatsApp, trust (Monday)

- [x] **FR-401 to 403, 405, 409, 410** Offers, expiry, donor reply parsing, replacement, donation confirmation, closing
- [x] **FR-404, BR-08** Phone reveal on accept; `mask_phone` everywhere; the privacy test
- [x] **FR-406, 407, 408** Planner, chooser with allowed actions and fallback, executor, limits; activity timeline UI (UI/UX 6.5)
- [x] **FR-411** Demo mode with time compression
- [x] **FR-501 to 507, 509, 510** WhatsApp: webhook verification, signature check, idempotency, conversation router, buttons with typed fallbacks, location request, language matching, 24-hour window check (verified on the simulated channel and with unit tests; live Meta sending is untested)
- [ ] Flip `CHANNEL=whatsapp` in the deployed environment and run the manual checklist (TRD section 14)
- [x] Test channel `CHANNEL=agent`: WhatsApp Agents chats ("receiver" plays the requester, "donor" plays Demo Donor A), polling, numbered replies instead of buttons, simulated fallback (unofficial API, unverified against Meta live; not a replacement for the Cloud API)
- [x] One-message intake in the team format (Name, Age, Case, Blood Group Required, Hospital, Attendant Contact) on web and WhatsApp; patient card shown to a donor only after they accept
- [x] English by default on every channel; Roman Urdu or Urdu only on request ("roman urdu", "urdu", "english")
- [x] Blood group "Any" on a request (blood bank decides) and "Unknown" for donors (registered, never matched, set later). Both need medical-advisor sign-off
- [x] Landing page at `/` (deliberate override of UI/UX 8.1; request box now at `/request`)
- [x] **FR-601 to 604** Duplicate detection, risk score, payment flag, review queue
- [x] **FR-605** Console: request detail with understanding panel, ranked donors with reasons, timeline, actions; map view (UI/UX 8.9)
- [x] **FR-102** WhatsApp donor onboarding
- [x] `scripts/demo_flow.py` passes FRD scenarios 1 to 5, 7 and 8 (scenarios 1, 8 and STOP run in the script; 2, 3, 4, 5, 7 are automated in `api/tests/test_phase2.py`)
- [ ] Responsive pass on the home, request, tracking, donor and console screens (UI/UX section 13 matrix)

Done when: the full demo script steps 1 to 6 and 8 work on the deployed site with real WhatsApp (or the simulated channel as fallback).

## Phase 3. Differentiators, polish, rehearsal (Tuesday morning, freeze before submission)

Do in this order, stop when time runs out:

- [ ] **P1: Cover a bag (FR-701 to 706)** with slip UI and blood bank screen
- [ ] **P1: Pre-donation check (FR-901 to 904)** rules plus fact sheet
- [ ] **P1: Thalassemia circle (FR-801 to 805)** at least one seeded circle with a swap scenario
- [ ] **P1: Trace page (FR-608)**
- [x] **P2: Analytics and forecast (FR-1001 to 1004)** on synthetic history, labelled (`/admin/analytics`: dashboard sentence, supply versus demand, shortage grid with recommendations, time to covered, forecast with a "Sample data" label)
- [x] Urdu strings for requester and donor flows; proofread by a native speaker
- [ ] **Slop audit and accessibility pass** (UI/UX section 13), record the `ai-design-tells` scores
- [ ] Final seed reset; set `DEMO_MODE=true` for rehearsal, `false` for any judged live run unless the script needs compression
- [ ] Pitch deck: problem (with the cited numbers), landscape slide, demo, safety split slide (what AI does and does not do), roadmap slide with all ten original modules
- [ ] **Record a backup demo video** of the working flow, with real WhatsApp if possible
- [ ] Rehearse the five-minute script twice, once with the simulated channel only
- [ ] Submit

## Cut list (what to drop first if behind)

1. P2 analytics and forecast (show a static sample screenshot labelled sample, or skip)
2. Trace page
3. Thalassemia circles (keep as a roadmap slide)
4. Pre-donation check (keep as a roadmap slide)
5. Cover a bag (the strongest differentiator, cut last among P1; at minimum keep the slip screen and blood bank screen with seeded data)
6. Real WhatsApp (fall back to the simulated phone; never cut the simulated channel)
7. Never cut: extraction with confirmation, matching with explanations, the coordinator agent with its timeline, phone masking, duplicate detection.

## Demo readiness checklist

- [ ] Deployed web and API are up; `/health` green
- [ ] Seed data loaded; no real personal data anywhere
- [ ] LLM key works; mock provider ready as a backup
- [ ] WhatsApp token is long-lived; allowlisted demo phones have messaged the number within 24 hours of the demo
- [ ] Two real phones and the simulated phone are arranged on screen
- [ ] Demo mode on (if used) and the "Demo clock" label visible
- [ ] Backup video and screenshots saved locally
- [ ] Charts and any sample data carry the "Sample data" label
- [ ] Every claim in the pitch has a source (see `01-PROJECT-BRIEF.md`)
