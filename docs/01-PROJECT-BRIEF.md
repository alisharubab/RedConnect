# 01. Project brief

**Name:** Red Connect (Urdu script in the UI: ریڈ کنیکٹ). Earlier working title: "Lahu" (now retired everywhere).
**Tagline options:** "Blood, when it's needed." / "Khoon ka intezam, ek message mein."
**Logo:** `assets/logo.svg` (lockup), `assets/logo-mark.svg` (app icon)
**Deadline:** 8 December 2026 (AI hackathon)
**Region for the pilot story:** Islamabad and Rawalpindi

> Name check still to do: confirm the domain and social handles for "Red Connect" are free before the pitch, and have a native speaker confirm the Urdu-script rendering of the name.

---

## 1. The problem

When a patient needs blood in Pakistan, the family usually has to find the donors themselves.

- WHO reported on World Blood Donor Day that Pakistan collects far fewer donations than it needs, with a deficit of about 2.3 million a year, and that only about 18% of donations are voluntary and unpaid while 82% come from family or replacement donors ([Dawn](https://www.dawn.com/news/amp/2007823)).
- In Rawalpindi district, a study of blood bank records found about 90% of donors were replacement donors and about 10% voluntary ([PMC9993266](https://pmc.ncbi.nlm.nih.gov/articles/PMC9993266)).
- Replacement donors carry a higher infection rate. A Pakistani review found HBV and HCV in 0.48% of voluntary donors against 4.15% of replacement donors, and described the transfusion system as fragmented and demand-driven ([PMC7646486](https://pmc.ncbi.nlm.nih.gov/articles/PMC7646486)).
- About a quarter of the national blood supply goes to transfusion-dependent thalassemia patients, who need blood again and again ([ProQuest abstract](https://www.proquest.com/docview/2460940145)).

The human version: someone's father is in surgery at PIMS, the hospital says "bring two donors", and the family spends the next hours phoning relatives, posting in Facebook groups and WhatsApp groups, and sometimes paying strangers.

## 2. What Red Connect does

1. **One message starts a request.** On the web or on WhatsApp, in Urdu, Roman Urdu or English. "PIMS mein kal subah 2 bag O+ chahiye, surgery hai."
2. **The system reads it.** Blood group, hospital, units, deadline and urgency are pulled out, shown back to the sender to confirm, and checked for duplicates and fakes.
3. **It finds the right donors.** Compatibility, eligibility, distance and past reliability are scored by deterministic code. Each match gets a plain-language reason.
4. **A coordinator agent runs the request.** It asks donors in waves, watches replies, widens the search when nobody answers, replaces dropouts and alerts a human when it is stuck. Every decision is written to a visible timeline.
5. **Donors stay in control.** Their number is shared only after they say "I can donate", for that request only.

Extras that make it more than a donor directory:

- **Cover a bag (P1).** Hospitals usually require a family member to bring a replacement donor for each bag. A voluntary donor can donate on behalf of a stranger's case and receive a verified slip the blood bank can accept. Goal: shift replacement donation toward voluntary donation.
- **Thalassemia circles (P1).** A small fixed group of donors for a recurring patient, with automatic rotation and reminders.
- **Pre-donation check chat (P1).** Donors answer a few eligibility questions before travelling to the blood bank. A pre-check only, never a diagnosis.

## 3. What already exists (and how we differ)

Be ready for this question from judges. Known Pakistani and local options, from public sources:

- **Facebook's blood donation feature**, launched in Pakistan in 2018, with 100,000+ people already in blood donation groups ([Meta](https://about.fb.com/news/h/pakistan-blood-donations)). Reach is huge, but posts are manual, unverified and unranked.
- **RedDrop**: app plus SMS notifications to matching volunteers, with requests pushed to social networks ([Dawn, 2017](https://www.dawn.com/news/1324228)).
- **GeoBlood**: geolocated donor registry ([ProPakistani](https://propakistani.pk/2016/08/05/using-technology-to-solve-the-blood-donor-patient-divide/)).
- **PakDonor** and student projects such as the LGU ACM blood bank portal ([LGU](https://www.bloodbank.lgu.acm.org/)): directories and request forms.

Our differences, stated honestly:

| Typical today | Red Connect |
|---|---|
| Form or Facebook post written by a stressed family member | One free-text message (WhatsApp or web), read and structured by AI, confirmed by the sender |
| Everyone with a matching blood group gets pinged | Eligibility-aware, distance-aware, reliability-ranked, wave-based contact, so people are not spammed |
| Nobody manages the request after posting | A coordinator agent tracks replies, replaces dropouts, widens the search, and logs why |
| Donor numbers exposed or requests unverified | Numbers revealed only after consent; duplicate and fake request checks |
| Replacement donation stays a family burden | "Cover a bag" gives voluntary donors a way to stand in (pilot idea) |

Do not claim "nobody does this". Say "existing tools connect people; Red Connect runs the request from first message to closed case."

## 4. Users

| Actor | Needs | Main channel |
|---|---|---|
| Requester (patient's attendant) | Fastest route from panic to donors; honest status | WhatsApp, web |
| Donor | Only relevant, safe, respectful requests; control of their contact details | WhatsApp, web (mobile first) |
| Coordinator (our admin, a volunteer or a society member) | See every open case, step in when the agent is stuck, review flags | Web (desktop first, works on tablet and phone) |
| Blood bank staff | Verify a slip quickly (Cover a bag) | Web (simulated screen in the hackathon) |

## 5. Scope tiers

Mapped to the ten modules in the original proposal.

| Tier | Item | Original module |
|---|---|---|
| **P0** | M1 Donor management | 1 |
| **P0** | M2 Request intake and AI understanding (web chat) | 2, 7 |
| **P0** | M3 Matching engine | 3 |
| **P0** | M4 Coordination and coordinator agent | 4 |
| **P0** | M5 WhatsApp channel (inbound requests, donor offers, status updates) | 7 |
| **P0** | M6 Trust and admin slice (duplicate check, masking, coordinator console) | 10 |
| **P1** | M7 Cover a bag | new |
| **P1** | M8 Thalassemia circles | new |
| **P1** | M9 Pre-donation check chat | 9 (reduced) |
| **P2** | M10 Analytics and demand forecast (on synthetic history, labelled) | 5, 10 |
| Roadmap | Hospital and blood bank integration, inventory, volunteers, awareness campaigns, other cities | 6, 8, 9 |

WhatsApp is P0 for the demo, but built after the web chat intake works, behind the channel adapter, so a Meta hiccup never kills the demo.

## 6. Where AI is used, and where it is deliberately not

| AI does | Code does (never the LLM) |
|---|---|
| Reads messy Urdu, Roman Urdu and English requests into structured fields | Blood group compatibility |
| Explains urgency in one line | Donor eligibility (interval, age, weight) |
| Understands donor replies ("haan, 30 min mein pohanch jaunga") | Ranking and scoring |
| Judges whether two requests are the same case | Contact masking and consent |
| Chooses between escalation actions the planner has approved, and says why | Timing rules and limits on what the agent may do |
| Writes messages in the sender's language | Closing a request or confirming a donation |
| Answers eligibility and myth questions from a fixed fact sheet | Medical decisions of any kind |

This split is the safety story. Say it out loud in the pitch.

## 7. Five-minute demo script

1. **Landing page.** Open requests shown as bag labels on a live board. One real-looking case is already half covered.
2. **A family member sends a WhatsApp message** (phone on screen): "PIMS mein aaj raat tak 2 bag O+ chahiye, surgery hai." The reply asks one clarifying question, then shows a confirmation with the understood fields.
3. **Split screen.** On the coordinator console the request appears. The "What we understood" panel shows the message with fields underlined. The ranked donor list shows scores and reasons.
4. **Donor phones** (two teammates' real WhatsApp, plus one simulated phone in the browser) receive the alert and tap "I can donate" or "I can't".
5. **The agent at work.** One donor declines and another does not answer for 5 minutes (time-compressed in demo mode). The timeline shows the agent widening the radius, replacing a donor and why.
6. **Closing the loop.** Requester confirms donation, the bag meter fills, donor cooldown starts.
7. **Cover a bag.** A voluntary donor covers a bag for a second case; the blood bank screen scans the slip and verifies.
8. **Trust.** Repeat the same request from another number. The duplicate check flags it.
9. **Roadmap slide** with the full original ten modules.

Be honest on stage about what is simulated: demo donors, time compression, the blood bank screen.

## 8. Likely judge questions

- **Is it safe?** Eligibility and compatibility are code with tests, not the LLM. Final suitability is always decided by the blood bank. The pre-check says so.
- **Privacy?** Phone numbers hidden until consent, per request. Minimal data. Synthetic data in the demo.
- **Fake requests and blood selling?** Verified sender number via WhatsApp, hospital check, duplicate detection, risk score, coordinator review queue. Facebook's product lead said in 2018 that soliciting payment for blood donation is illegal in Pakistan ([Tribune](https://tribune.com.pk/story/1698493/entertainment)); our terms ban it and the system flags requests that mention money.
- **Would hospitals accept a Cover a bag slip?** That needs a pilot agreement with a blood bank. For now it is a designed and demonstrated flow.
- **WhatsApp limits?** Business-initiated messages outside a 24-hour window need approved templates. Donors opt in by messaging first, which opens the window. See TRD section 10.
- **What if the LLM is wrong?** The sender confirms the extracted fields before anything happens, and the fallback to a rules-based parser keeps the flow alive.

## 9. Assumptions and open questions

- Eligibility defaults (age 18 to 60, weight at least 50 kg, 90 days between whole-blood donations for men and 120 for women) are conservative, configurable defaults. WHO guidance and blood services vary, with allowed donation frequency ranging from 56 to 120 days across countries ([PubMed review](https://pubmed.ncbi.nlm.nih.gov/19788512/), [WHO](https://www.who.int/campaigns/world-blood-donor-day/who-can-give-blood)). **A medical advisor should confirm these before any real use.**
- Hackathon rules (team size, submission format, whether live demos are required, judging criteria) have not been checked here. Adjust the demo script once known.
- Which LLM provider and credits the team has is unknown; the TRD keeps the provider swappable.
- A WhatsApp Business test number can message only a short allowlist of recipients (Meta's test setup supports five), so real-phone demo donors are limited to about five people.
