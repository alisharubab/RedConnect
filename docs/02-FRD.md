# 02. Functional requirements document (FRD)

Status of each requirement: **P0** must work in the demo, **P1** build if P0 is done, **P2** only with spare time.
IDs are stable. Reference them in commits and in the build plan.

---

## 1. Purpose and scope

Red Connect connects people who need blood with eligible nearby voluntary donors and runs the request until the case is covered. This document says what the system does. `03-TRD.md` says how. `04-UI-UX.md` says how it looks.

In scope for the hackathon: modules M1 to M9 (M10 as a labelled sample). Out of scope: real hospital integration, payments, any medical advice, any use with real patient data.

## 2. Actors

| ID | Actor | Description |
|---|---|---|
| A1 | Requester | Patient's attendant or relative who needs blood. Needs no account to start. |
| A2 | Donor | Registered volunteer with a blood group, location and availability. |
| A3 | Coordinator | Our volunteer or admin. Sees all requests, reviews flags, can intervene. |
| A4 | Blood bank staff | Verifies Cover a bag slips. Simulated screen in the hackathon. |
| A5 | System agent | The coordinator agent that runs requests automatically within rules. |

## 3. Glossary

- **Request**: one patient case needing a blood group, a number of units (bags) and a deadline.
- **Offer**: one invitation sent to one donor for one request.
- **Wave**: a batch of offers sent together.
- **Unit / bag**: one whole-blood donation. (Platelets are counted in donations.)
- **Component**: `whole_blood` or `platelets`. Plasma and red cells only are roadmap.
- **Slip**: a verifiable record that a voluntary donor covered a bag for a request (M7).
- **Circle**: a fixed group of donors for a recurring patient (M8).
- **Channel**: how we talk to a person: `web`, `whatsapp` or `simulated`.

## 4. Module overview

| Module | Name | Tier |
|---|---|---|
| M1 | Donor management | P0 |
| M2 | Request intake and AI understanding | P0 |
| M3 | Donor matching | P0 |
| M4 | Coordination and the coordinator agent | P0 |
| M5 | WhatsApp channel | P0 |
| M6 | Trust, privacy and the coordinator console | P0 |
| M7 | Cover a bag | P1 |
| M8 | Thalassemia circles | P1 |
| M9 | Pre-donation check chat | P1 |
| M10 | Analytics and demand forecast | P2 |

---

## 5. Requirements

### M1. Donor management (P0)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-101 | A person can register as a donor on the web in under 90 seconds. Fields: name, phone, blood group (8 types), sex, date of birth, weight band (under 50 kg / 50 kg or more), area (map pin or area picker), last donation date (optional), consent checkbox. | Form validates; a donor row exists; phone stored in E.164 (+92...). Blocked with a clear message if age under 18 or over 60 or weight under 50 kg. |
| FR-102 | A person can register through WhatsApp by sending "JOIN" (or "donor"), then answering short questions, including sharing a location pin. | Same donor row as FR-101. Conversation can resume after interruption. |
| FR-103 | Donor has an availability toggle: Available, Not available, Snooze for 7 or 30 days. | Unavailable or snoozed donors never receive offers. Snooze ends automatically. |
| FR-104 | System computes `next_eligible_date` from last donation date, sex and the interval rules (BR-03). | Donors before that date are not matched (BR-02) and see "Eligible again on 14 Jan". |
| FR-105 | Donor profile page shows: blood group, eligibility status and countdown, history of offers and donations, reliability stats (replied, accepted, showed up), a plain impact count ("3 requests helped"). | Numbers match database rows. No vanity badges beyond the impact count. |
| FR-106 | Donor can edit details, change area, pause, or delete their account and data. | Deletion removes personal fields within one request; offers keep anonymised counts. |
| FR-107 | A coordinator can seed and bulk-import donors from CSV (synthetic data for the demo). | `make seed` creates about 80 donors across Islamabad and Rawalpindi with realistic spread of groups and reliability. |

### M2. Request intake and AI understanding (P0)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-201 | Anyone can start a request from the home page by typing or pasting a message in Urdu script, Roman Urdu or English. No account needed. | Request page needs only the text box and a contact number. |
| FR-202 | The system extracts: blood group, Rh, component, units, hospital, ward or city area (if given), needed-by time, patient first name or initials (optional), urgency level, contact number (from channel), and the reason for urgency. | On the 30-message evaluation set (TRD appendix B): blood group correct on at least 95%, hospital on at least 85%, units on at least 85%, urgency level on at least 80%. |
| FR-203 | Extraction output shows, for each field, the phrase it came from, and flags any value it assumed ("units not mentioned, assumed 1"). | UI underlines source phrases and shows an "assumed" mark. |
| FR-204 | If blood group, hospital or units are missing or unclear, the system asks at most two follow-up questions, in the sender's language, then proceeds with flagged assumptions. | Never more than two follow-ups. |
| FR-205 | Sender must confirm the understood fields ("Looks right, send" / "Fix something") before donors are contacted. For Critical urgency, confirmation is one tap. | No offers are sent from an unconfirmed request. |
| FR-206 | Hospital names are matched to a known list of Islamabad and Rawalpindi hospitals with location. Unknown hospitals are accepted as free text and flagged for the coordinator. | Fuzzy match handles spelling variants ("PIMS", "Pims hospital", "Pakistan Institute of Medical Sciences"). |
| FR-207 | Urgency levels follow BR-05. The reason for urgency is one plain sentence. | Reason is shown to the coordinator and, shortened, to donors. |
| FR-208 | The requester receives a tracking link (`/r/<code>`) showing status, bags covered, and donors confirmed (first names only). | Link works without login; code is unguessable (at least 8 random characters). |
| FR-209 | Requester can cancel, mark "covered elsewhere", or edit units and deadline. | Active offers are cancelled and donors are told politely. |

### M3. Donor matching (P0)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-301 | Hard filters (code, no LLM): compatible blood group (BR-01), eligible by date (BR-02), available, not already offered for this request, not declined this request, within the current search radius. | Unit tests cover all 8 recipient groups and boundary dates. |
| FR-302 | Remaining donors are scored 0 to 100 from: distance, reliability, exact-group preference, time since last donation, response speed (TRD section 8). Weights come from `config/rules.yaml`. | Same inputs always give the same ranking. |
| FR-303 | Each ranked donor has a plain reason built from the top scoring factors ("2.1 km away, answered 4 of 5 past requests, eligible since March"). | Reason is generated from score components, not free-form AI text. |
| FR-304 | Prefer exact group match over a universal donor (for example, ask O+ donors before O- for an O+ patient) to conserve scarce groups. | Verified by test. |
| FR-305 | Coordinator can see the ranked list with scores and reasons, and can manually add or exclude a donor. | Manual actions are written to the timeline. |
| FR-306 | Platelet requests (P1) match on exact ABO group only in the MVP and show "hospital to confirm suitability". | Documented limitation in the UI. |

### M4. Coordination and the coordinator agent (P0)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-401 | After confirmation, the agent contacts donors in waves per BR-06. The target is units needed plus a small buffer. | First offers are sent within 30 seconds of confirmation. |
| FR-402 | Offers expire per BR-07. Expired offers count as no response. | State changes recorded. |
| FR-403 | Donor replies are understood in free text and button taps: accept (with optional ETA), decline (with optional reason), question, snooze. | "haan aa raha hun 20 min mein" becomes accepted with ETA 20 min. |
| FR-404 | When a donor accepts, they get the hospital name and location pin; the requester gets that donor's first name, ETA and phone (consent rule BR-08). | Phone is not exposed before acceptance. |
| FR-405 | If a donor declines, expires or reports a no-show, the agent replaces them with the next ranked donor without human action. | Replacement offer is sent within 30 seconds of the vacancy. |
| FR-406 | If a wave gets too few responses, the agent chooses among planner-approved actions: widen radius, send an extra wave, relax a soft rule, alert coordinator, publish a shareable card. | The chosen action and its one-line rationale are logged. |
| FR-407 | Every agent decision is written to the request timeline (time, action, reason). | Timeline is visible to coordinators; a short version is visible to requesters. |
| FR-408 | The agent never exceeds its limits: max donors contacted per request, max messages per donor per day (BR-09), no contacting of ineligible donors, no changing request facts. | Enforced in code before any action executes. |
| FR-409 | The requester confirms each donation (button or web). Confirmed donations update the bag meter, donor history and cooldown. | `next_eligible_date` updated from confirmed donation date. |
| FR-410 | When the covered count equals units needed, status becomes Covered and pending offers are cancelled with thanks. | No donor is left waiting. |
| FR-411 | Demo mode compresses timers (minutes to seconds) via a config flag. | Visible "Demo clock" label in the console when on. |

### M5. WhatsApp channel (P0)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-501 | A person can send a free-text message to the Red Connect WhatsApp number. The system identifies intent: new request, donor reply, join as donor, status check, eligibility question, other. | At least 90% correct intent on the evaluation set. |
| FR-502 | A new-request message creates a draft request, follows FR-202 to FR-205, and replies with a confirmation containing reply buttons. | Whole flow works from WhatsApp alone, no web visit. |
| FR-503 | Donor offers are sent as WhatsApp messages with reply buttons: "I can donate", "I can't". A typed reply ("1" or "haan") also works. | Works when button payloads fail (some clients return errors on button taps). |
| FR-504 | Requesters receive status updates by WhatsApp: request received, donors being contacted, a donor confirmed, covered, cancelled. | One short message per event, not per internal step. |
| FR-505 | Location: the donor is asked to share a location pin at registration; the requester can share one instead of typing the hospital. | Pin is stored as lat/lng. |
| FR-506 | Replies match the sender's language: Urdu script, Roman Urdu or English. | Language detected per conversation and per message. |
| FR-507 | Outside the 24-hour customer service window, only approved template messages may be sent (TRD section 10). The system checks the window before every send and falls back to the simulated or web channel. | No attempt to send free-form text outside the window. |
| FR-508 | A `SimulatedChannel` exists with a browser "phone" UI so the whole flow runs without WhatsApp. | Demo path works with `CHANNEL=simulated`. |
| FR-509 | Webhook handling is idempotent: the same incoming message ID is never processed twice. | Verified by test. |
| FR-510 | A person can say "STOP" at any time to stop all messages. | Donor marked unavailable; requester updates stop. |

### M6. Trust, privacy and the coordinator console (P0)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-601 | Duplicate detection: a new request is compared with open requests (same hospital area, compatible group, close time, similar patient name, different or same sender). Duplicates are linked, not silently merged. | Coordinator sees "Possible duplicate of R-1043" with a one-click merge or keep. |
| FR-602 | Risk score 0 to 1 from: sender number age and request frequency, mentions of money, hospital unknown, duplicate likelihood, unrealistic units. Bands per BR-10. | High-risk requests are held for coordinator review (Critical cases alert the coordinator immediately). |
| FR-603 | Requests that mention payment for blood are flagged. | Flag appears in the review queue. |
| FR-604 | Donor phone numbers are masked everywhere in the UI and API until accepted for that request (BR-08). | API tests: list and detail endpoints never return raw phone for non-accepted offers. |
| FR-605 | Coordinator console (web): live board of open requests with urgency, bag meter, age and flags; map of requests, hospitals and donors; request detail with timeline and ranked donors; review queue. | Works on laptop and tablet; usable on phone. |
| FR-606 | Role-based access: coordinators need login; donors see only their own data; public tracking pages show no phone numbers. | Verified by tests. |
| FR-607 | An audit trail records who or what changed any request or offer. | Timeline table is append-only. |
| FR-608 | A "Trace" view (P1) shows each AI call: purpose, input snippet, output, latency, and whether a fallback ran. | Helps judges and debugging; hides personal data. |

### M7. Cover a bag (P1)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-701 | A request can be marked "replacement donor required" (the hospital insists on one donor per bag). | Flag set by requester or coordinator. |
| FR-702 | Donors can browse open "cover a bag" cases (hospital, group, deadline; no patient name) and offer to cover one bag. | Only eligible, compatible-or-any-group donors per hospital policy (see note) can offer. |
| FR-703 | When a donor commits, the system issues a **slip**: unique code and QR, request code, bag number, donor first name, blood bank to visit, valid-until time. | Slip viewable on phone; shareable as an image. |
| FR-704 | Blood bank screen (A4): scan or type a slip code to see its details and mark "Received". | Status moves to Covered by stand-in; requester is notified. |
| FR-705 | Slips expire and can be revoked. A used slip cannot be reused. | Tested. |
| FR-706 | Clear copy that slip acceptance depends on the hospital's policy; this feature is a pilot concept. | Visible in UI and in the pitch. |

Note: Whether a stand-in donor must match the patient's group depends on each hospital's policy, which we have not verified. Make it a per-hospital setting (`replacement_policy`), default "any eligible donor", and confirm the real policy with a blood bank before any pilot claim.

### M8. Thalassemia circles (P1)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-801 | A coordinator can create a circle for a recurring patient: group, interval (for example every 21 days), hospital or centre, 4 to 8 members. | Circle page lists members and next dates. |
| FR-802 | Donors can join a circle from their profile or by invitation. | Eligibility respected on join. |
| FR-803 | The system schedules the next transfusion, picks the member whose eligibility fits, and sends a confirmable reminder. | Rotation avoids donors inside their cooldown. |
| FR-804 | If the chosen member declines, the agent swaps in another member or an outside donor. | Same replacement logic as FR-405. |
| FR-805 | Circle shows a simple calendar of the next six cycles. | Rendered per UI spec. |

### M9. Pre-donation check chat (P1)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-901 | Donors can open a short check ("Can I donate today?") asking about age, weight, recent donation, recent illness or procedures, pregnancy or breastfeeding, travel, and medication. | Rules in `config/rules.yaml`; asked one at a time. |
| FR-902 | Result is Likely fine, Wait (with date), or Ask the blood bank. Never "approved" or "diagnosis". | Wording reviewed against the FRD safety rules. |
| FR-903 | The chat answers myths and facts questions from a fixed fact sheet only; if the answer is not in the sheet it says so and suggests the blood bank. | No invented medical claims. |
| FR-904 | The disclaimer is shown at the start and in the result: "This is a pre-check. The blood bank makes the final decision." | Always visible. |

### M10. Analytics and demand forecast (P2)

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-1001 | Dashboard: open requests, time to first donor accepted, time to covered, acceptance rate, donors by group and area. | Real numbers from our own data. |
| FR-1002 | Supply versus demand per blood group and per area, as a shortage grid. | Colour plus numbers. |
| FR-1003 | A 14-day demand forecast per blood group using a simple model on **synthetic history**, clearly labelled "Sample data". | Label cannot be hidden. |
| FR-1004 | Recommendation line: "O- donors are scarce in Rawalpindi: invite 20 more". | Generated from the grid, not made up. |

---

## 6. Business rules

### BR-01. Compatibility (red cell / whole blood, donor to recipient)

| Patient group | Compatible donor groups, best first |
|---|---|
| O- | O- |
| O+ | O+, O- |
| A- | A-, O- |
| A+ | A+, A-, O+, O- |
| B- | B-, O- |
| B+ | B+, B-, O+, O- |
| AB- | AB-, A-, B-, O- |
| AB+ | AB+, AB-, A+, A-, B+, B-, O+, O- |

Whole blood requests use the table above. Platelets in the MVP: exact ABO group match required, hospital confirms. The final suitability decision is always the blood bank's.

### BR-02. Eligibility (all values configurable in `config/rules.yaml`)

A donor is eligible if all of these hold:
- age 18 to 60 (default; WHO guidance allows up to 65 in many places)
- weight 50 kg or more
- `today >= next_eligible_date`
- marked available and not snoozed
- no active deferral set by a coordinator

Hemoglobin is not self-reported in the app. The blood bank tests it. The pre-check chat only tells people it will be tested.

### BR-03. Donation interval (defaults)

- Men: 90 days. Women: 120 days. Unknown sex: 120 days.
- `next_eligible_date = last_donation_date + interval`.
- These are conservative defaults. A medical advisor must confirm.

### BR-04. Units and buffer

Target confirmed donors = units needed + buffer, where buffer is 1 for Critical and Urgent (max 4 total), 0 for Planned.

### BR-05. Urgency levels

| Level | When | Reason examples |
|---|---|---|
| Critical | Needed within 6 hours, or an emergency: accident, active bleeding, delivery complications, surgery today | "Surgery tonight" |
| Urgent | Needed within 24 hours | "Needed tomorrow morning" |
| Planned | More than 24 hours away, or recurring | "Scheduled transfusion" |

The AI proposes the level and a reason. The sender can change it. A coordinator can override.

### BR-06. Waves (defaults)

| Level | Wave 1 | Wait | Wave 2 | Wait | Wave 3 and beyond |
|---|---|---|---|---|---|
| Critical | top 5 within 5 km | 5 min | next 5 within 10 km | 5 min | next 10 within 20 km, coordinator alerted, shareable card offered |
| Urgent | top 5 within 8 km | 15 min | next 5 within 15 km | 20 min | up to 25 km, coordinator alerted |
| Planned | top 3 within 10 km | 60 min | next 5 within 20 km | 2 h | up to 30 km |

If fewer donors qualify, the next wave starts immediately.

### BR-07. Offer expiry

Critical 10 minutes, Urgent 30 minutes, Planned 4 hours.

### BR-08. Contact consent and masking

- A donor's phone is revealed to the requester only after that donor accepts that request.
- The donor is told this in the offer message ("Your number will be shared if you accept").
- Requester's phone is shared with an accepting donor only if the requester agreed at confirmation.
- Public tracking pages and the console show masked numbers (+92 3** *** *42) until acceptance.

### BR-09. Contact limits

- Max 2 offers per donor per day (Critical requests may add 1).
- Max 40 donors contacted in total per request unless a coordinator raises it.
- Quiet hours 23:00 to 06:00 local: only Critical offers are sent.
- "STOP" ends all messages immediately.

### BR-10. Risk bands

| Score | Behaviour |
|---|---|
| under 0.4 | Auto-approved |
| 0.4 to 0.7 | Auto-approved, flagged in the console |
| over 0.7 | Held for coordinator approval. If Critical, coordinator is alerted instantly and can approve in one tap. |

### BR-11. Prohibited content

Any request or message offering or asking for payment for blood is flagged. The platform terms forbid it.

---

## 7. State machines

### Request

`draft` → `pending_confirmation` → (`held_for_review` →) `open` → `covered` → `fulfilled`
Side exits: `cancelled`, `expired`, `covered_elsewhere`, `flagged`.
`open` has an internal counter `wave = 1..n`.

### Offer

`queued` → `sent` → `accepted` → `donated`
Other ends: `declined`, `expired`, `cancelled`, `no_show`, `replaced`.

### Slip (M7)

`issued` → `received`. Other ends: `expired`, `revoked`.

---

## 8. Message catalogue (for WhatsApp and web)

Short, sentence case, one job each. Provide English, Roman Urdu and Urdu script. Have a native speaker proofread the Urdu before the demo.

| Event | English | Roman Urdu |
|---|---|---|
| Request understood | "I understood: 2 bags of O+ at PIMS, needed today by 10 pm, surgery. Is this right?" Buttons: Looks right / Fix something | "Maine samjha: PIMS mein aaj raat 10 baje tak 2 bag O+, surgery. Sahi hai?" |
| Donor offer | "O+ blood is needed at PIMS, 2.1 km from you, by 10 pm tonight. Your number will be shared if you accept. Can you donate?" Buttons: I can donate / I can't | "PIMS mein O+ khoon ki zaroorat hai, aap se 2.1 km door, aaj raat 10 baje tak. Agar aap haan karein to aap ka number share hoga. Kya aap de sakte hain?" |
| Donor accepted (to requester) | "Ali has confirmed and is about 20 minutes away. Call him on +92... " | "Ali ne haan kar di hai, taqreeban 20 minute mein pohanch jayenge. Number: +92..." |
| Covered | "All 2 bags are covered. Thank you for using Red Connect." | "Dono bag ka intezam ho gaya hai." |
| Not enough responses | "We are still looking and have widened the search. A coordinator has been told." | "Hum abhi dhoond rahe hain, search barha di hai. Coordinator ko bata diya gaya hai." |

Urdu script versions of the three most important messages (to be proofread):

- Offer: "آپ کے قریب O+ خون کی ضرورت ہے۔ اگر آپ ہاں کہیں گے تو آپ کا نمبر شیئر کیا جائے گا۔ کیا آپ عطیہ دے سکتے ہیں؟"
- Confirmation: "میں نے یہ سمجھا ہے۔ کیا یہ درست ہے؟"
- Covered: "ضرورت کے مطابق خون کا انتظام ہو گیا ہے۔ شکریہ۔"

---

## 9. End-to-end acceptance scenarios

These double as the demo and as `scripts/demo_flow.py`.

1. **Happy path.** Roman Urdu message on WhatsApp, O+, 2 units, PIMS, surgery tonight. Confirmed in one tap. Five donors are ranked. Two accept. Requester confirms both donations. Request moves to `fulfilled`. Both donors enter cooldown.
2. **Dropout.** One accepted donor reports no-show. Replacement offer goes out in under 30 seconds. Timeline shows the reason.
3. **Silence.** No replies for one wave. Agent widens the radius, logs the rationale, alerts the coordinator at wave 3.
4. **Duplicate.** The same case is submitted from a second number. It is linked and flagged.
5. **Missing info.** Message "blood chahiye PIMS" gets two follow-up questions, then a flagged confirmation.
6. **Urdu script input.** "پمز میں اے پازیٹو خون چاہیے" extracts A+ and PIMS.
7. **Ineligible donor.** A donor within the cooldown is never contacted for any request.
8. **Privacy.** Every list endpoint is checked for raw phone numbers.
9. **Cover a bag (P1).** Slip issued, scanned at the blood bank screen, request updated.
10. **Circle (P1).** A circle schedules the next cycle and swaps a declining member.

## 10. Non-functional requirements (summary, details in the TRD)

- Webhook acknowledgement under 3 seconds; extraction under 6 seconds typical.
- First donor notified within 30 seconds of confirmation.
- Works on current Chrome, Safari, Edge and Firefox; responsive from 360 px wide to 1920 px.
- WCAG AA contrast, keyboard operable, readable in Urdu script.
- Light theme only.
- No real personal data in the demo; all donor data synthetic.
