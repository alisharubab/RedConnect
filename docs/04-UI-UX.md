# 04. UI and UX specification

This document is binding for anyone (human or Claude Code) building screens. Behaviour comes from `02-FRD.md`. If you want to deviate, change this document first.

**Goal:** a light, clear, bilingual interface that works on a phone in a hospital corridor and on a coordinator's laptop, and that does not look like it came out of an AI template.

---

## 1. Design intent

Red Connect's world is blood bank paperwork: bag labels with a big blood group, colour-coded by group; triage tags; requisition slips with a tear-off stub; a ward whiteboard of who is needed where. The interface borrows that vocabulary instead of the usual SaaS kit.

Three ideas carry the whole design:

1. **The blood group is the hero graphic.** A large, colour-coded tile (O+, A−, AB+) is the most recognisable object on every screen.
2. **Units are bags, not percentages.** Progress is shown as a row of bag outlines that fill as donors commit and donate.
3. **Show the AI by showing its work, not its logo.** No sparkles. The AI appears as "What we understood" (the message with fields underlined) and "Activity" (a plain timeline of decisions with reasons).

Tone: calm, direct, bilingual. Urgency comes from clarity, not alarm. Red means blood or urgency, never decoration.

Light theme only (`color-scheme: light`).

## 2. What makes UI look "AI-made" (research summary) and what we do instead

We searched GitHub and the web for catalogues of AI design tells. The recurring ones:

- Inter (or Roboto) for everything, and a stock type scale like 12/14/16/18/24/30/36/48 ([ux-skill ban list](https://github.com/Laith0003/ux-skill/wiki/How-to-detect-AI-slop-in-your-design), [dev.to](https://dev.to/alanwest/why-every-ai-built-website-looks-the-same-blame-tailwinds-indigo-500-3h2p)).
- Purple-to-blue gradients, gradient text, glassmorphism, 3D blobs ([Towards AI](https://pub.towardsai.net/10-signs-of-ai-generated-design-and-how-to-make-yours-not-look-like-it-482ff7da81fc), [Utsubo](https://www.utsubo.com/blog/built-with-ai-trust-signals-2026)).
- Centred hero, then three identical icon cards, then testimonials, then CTA, then footer ([dev.to](https://dev.to/binbreeze/why-every-ai-generated-template-looks-the-same-and-how-im-fighting-it-3lo2)).
- One border radius and one soft shadow on every card, cards inside cards, multi-colour pills ([ai-design-tells](https://pypi.org/project/ai-design-tells/)).
- The AI-assistant reflex: a sparkle icon, an "AI-powered" label, a pill badge above the headline ("New", "Beta", "Now with AI") ([ai-design-tells](https://pypi.org/project/ai-design-tells/), [dev.to](https://dev.to/alexander_mia_9/i-got-sick-of-my-claude-code-ui-slop-so-i-crystallized-it-into-a-go-cli-2hni)).
- Emoji used as icons, default Lucide icons, unstyled shadcn components ([dev.to](https://dev.to/alexander_mia_9/i-got-sick-of-my-claude-code-ui-slop-so-i-crystallized-it-into-a-go-cli-2hni)).
- Coloured left borders on cards, called out by a designer as nearly as reliable a tell as em dashes ([Robots on Payroll](https://robotsonpayroll.substack.com/p/how-to-avoid-that-vibe-coded-look)).
- Copy tells: buzzword soup, em-dash confetti, "unlock your potential" headlines ([Utsubo](https://www.utsubo.com/blog/built-with-ai-trust-signals-2026)).
- Fake dashboards with meaningless numbers in a floating glass panel.

Tools and catalogues we used as reference (read them, or run them on the finished UI):

- `ai-design-tells`: a measurable list of 27 tells with a detector CLI (`pip install ai-design-tells`, then `ai-design-tells page.html`) ([PyPI](https://pypi.org/project/ai-design-tells/), [GitHub](https://github.com/hankimis/ai-design-tells)).
- Anti-AI-slop ban list with a "do instead" for each pattern ([ux-skill wiki](https://github.com/Laith0003/ux-skill/wiki/Anti-AI-slop-ban-list)).
- `zero-slop`: four agent skills for design direction, UX, slop review and making things real ([GitHub](https://github.com/eid0lon/zero-slop)).
- Impeccable's anti-pattern guide, built on the frontend-design skill ([Mintlify docs](https://www.mintlify.com/pbakaus/impeccable/concepts/anti-patterns)).
- Also named in roundups of repos that fight generic UI: UI/UX Pro Max, Taste Skill, Hallmark.
- Anthropic's frontend-design skill, which also warns against defaults such as warm-cream-plus-terracotta, near-black-plus-acid-green, all-caps eyebrow labels above every heading, middle-dot meta strings, "WORD, fragment" labels, monospace for small data labels and arrows appended to buttons.

### Red Connect ban list (do not ship any of these)

| Do not | Do instead |
|---|---|
| Inter, Roboto, Open Sans, Space Grotesk as the identity font | Familjen Grotesk + Public Sans (section 4) |
| Purple, indigo, or blue-to-purple anything; any decorative gradient | Flat colour. Tint scales of our own palette |
| Sparkle, wand, robot, brain or chip icons; "AI-powered" or "Powered by AI" labels; robot avatars | Show the work: understood fields, reasons, timeline |
| Emoji as icons or bullets | Real icon set, used sparingly, or plain words |
| Hero + three identical cards + testimonials + CTA | The live request board and the request box (section 8.1) |
| One radius and one shadow everywhere | A radius hierarchy; flat surfaces; shadow only on floating layers |
| Cards inside cards; multi-colour pill clusters | One level of container; one status chip per object |
| Coloured left border accents on cards | Blood-group tile or status chip carries the colour |
| Big-number KPI tiles with a gradient accent | A sentence with numbers inline, and real charts |
| Eyebrow labels in ALL CAPS above every heading; middle-dot meta strings; "WORD, fragment" labels | Sentence case headings only. Say it in a sentence |
| Monospace for small data labels; "→" on every link and button | Tabular numerals in our own fonts; plain verbs |
| Accenting one word of a headline in italic or a colour | Plain headline |
| Stock photos, 3D blobs, mesh backgrounds, glass panels | Type, data and the map |
| Fade-and-slide-up on every section; hover lift on every card | One orchestrated moment (section 5) |
| Em-dash confetti and buzzwords in copy | Short sentences; plain verbs |
| Lorem ipsum, invented testimonials, invented partner logos | Real or clearly labelled sample content only |

Swap test: if the page would survive swapping our name and logo for another product's, it is too generic. Change it.

## 3. Colour

Light theme. All values are tokens (`--color-*`). Contrast figures are against white unless noted.

| Token | Hex | Use |
|---|---|---|
| `paper` | `#F4F6F8` | Page background (a cool pale grey, not cream) |
| `surface` | `#FFFFFF` | Cards, sheets, inputs |
| `sunken` | `#EAEEF2` | Input fields, table stripes, empty slots |
| `line` | `#D5DBE3` | 1 px borders, dividers |
| `ink` | `#232A35` | Body text and headings (not a near-black) |
| `ink-2` | `#566070` | Secondary text (6.4:1) |
| `ink-3` | `#7A8494` | Placeholder and disabled only (not for readable text) |
| `blood` | `#A81C2E` | Blood: logo, blood actions, Critical (7.3:1) |
| `blood-hover` | `#8C1625` | Hover and pressed |
| `blood-tint` | `#F9E7EA` | Soft backgrounds for Critical items |
| `amber` | `#9A5B00` | Urgent text (5.4:1) |
| `amber-tint` | `#FBEBCF` | Urgent backgrounds |
| `green` | `#1F7A56` | Covered, confirmed, success (5.3:1) |
| `green-tint` | `#DDF1E8` | Success backgrounds |
| `link` | `#2F5F9E` | Links (6.5:1), always underlined |

### Blood-group colours

Inspired by the colour coding on blood bag labels (the exact convention varies by country, so this is our own scheme, not a copy).

| Group | Fill | Text on fill |
|---|---|---|
| O | `#2F6FB5` | white (5.1:1) |
| A | `#E3A81C` | `ink` (6.8:1) |
| B | `#C2456F` | white (4.8:1) |
| AB | `#46505F` | white |

Rh encoding: **positive = solid fill, negative = outlined** (2 px border in the group colour, tint background, `ink` text). The letters and the sign are always printed, so colour is never the only signal.

### Rules

- Red (`blood`) means blood or urgency. Do not use it for generic buttons, links, or decoration.
- Two button families: **blood action** (garnet, white text) only for "Request blood", "I can donate", "Cover a bag"; **standard** (ink, white text) for everything else. Secondary is outlined ink. Quiet is text only.
- No gradients. No colour washes.
- Status chips: one per object, text label always present.

## 4. Typography

| Role | Font | Notes |
|---|---|---|
| Display, headings, blood-group glyphs, numerals | **Familjen Grotesk** (500, 600, 700) | If unavailable, use Schibsted Grotesk or Bricolage Grotesque, never Inter |
| Body and UI | **Public Sans** (400, 500, 600) | |
| Urdu script | **Noto Nastaliq Urdu** (400, 600) | Needs generous line height |

Self-host with `next/font` and `font-display: swap`. Provide a system fallback stack.

**Scale** (modular, ratio 1.2 from 16 px, deliberately not the stock Tailwind scale): 13, 16, 19, 23, 28, 33, 40, 48. Blood-group XL glyph: 96 to 120. Use `rem`.

- Body 16 px, line-height 1.55. Headings line-height 1.15, tracking -0.01em. Public Sans caption 13 px.
- Maximum line length 70 characters for body text.
- Sentence case everywhere. No all-caps labels, no letter-spaced small caps.
- Tabular numerals (`font-variant-numeric: tabular-nums`) for counts, times, distances, codes.
- Urdu: render about one scale step larger than Latin, line-height 2.0 to 2.2.

## 5. Shape, space, elevation, icons, motion

- **Space:** 4 px base. Steps 4, 8, 12, 16, 24, 32, 48, 72. Generous vertical rhythm between sections (48 to 72), tight inside components.
- **Radius hierarchy:** blood-group tile 8, input and button 10, container panel 14, bottom sheet and modal top corners 20, status chip fully round. Do not use one radius for everything.
- **Elevation:** containers are flat (tone change from `paper` to `surface`, plus a `line` border where needed). Only floating layers (menus, sheets, toasts, map popovers) get a shadow: `0 8px 24px rgba(35,42,53,0.12)`.
- **Icons:** Phosphor (regular weight, 20 px). Use only for navigation, map controls and where a word alone is ambiguous. Never inside coloured circles above card titles. Banned: sparkles, wand, robot, brain, chip, lightning-for-AI.
- **Imagery:** none. No photos, illustrations, blobs or mesh backgrounds.
- **Motion:** pages are static. There is exactly one orchestrated moment: **when a donor confirms, their bag in the bag meter fills** (a 350 ms rise, ease-out) and the matching timeline entry appears once. Other motion only answers a person's action (a sheet opening, a toast confirming). Respect `prefers-reduced-motion` (fill instantly).

## 6. Signature components

### 6.1 Blood-group tile

Sizes: 28 (inline), 44 (lists), 72 (cards), 120 (hero). Fonts: Familjen Grotesk 700. Positive solid, negative outlined (section 3). Always includes the letters and the sign. Accessible name: "O positive".

### 6.2 Bag meter

A row of bag outlines, one per unit needed (max 6 shown, then "+n"). Three states, distinguishable without colour:
- empty: outline only
- accepted, not yet donated: outline with diagonal hatch
- donated and confirmed: solid green

Always followed by text: "1 of 3 bags covered, 1 donor on the way". The meter is also announced by `aria-live="polite"` when it changes.

### 6.3 Request label

The standard way to show a request in lists and on the live board. A bag-tag layout:

```
┌────────────────────────────────────────────┐
│ ┌──────┐  PIMS, Islamabad                  │
│ │  O+  │  Needed by 10 pm today            │
│ └──────┘  [Critical] Surgery tonight       │
│                                            │
│  ▭ ▨ ▨   1 of 3 bags covered, 1 on the way │
└────────────────────────────────────────────┘
```
One container, no inner cards, no coloured left border. The status chip is the only coloured text besides the tile.

### 6.4 Understanding panel ("What we understood")

Shows the sender's own message with the phrases the system used underlined (underline colour = field colour, text stays `ink`). Beside or below it, a field list:

```
Your message
"PIMS mein kal subah tak 2 bag O+ chahiye, surgery hai"
  ───┬──   ──────┬────── ┬─── ──┬─   ──┬──    ───┬───
     │           │       │      │      │         └ reason
Blood group  O+        from "O+"
Bags         2         from "2 bag"
Hospital     PIMS      from "PIMS"                 [Change]
Needed by    Tomorrow, 9 am   from "kal subah tak"  [Change]
Urgency      Urgent    Surgery tomorrow morning    [Change]
Not mentioned: patient name (optional)

[ Looks right, send ]   [ Fix something ]
```
Assumed values show the word "assumed" in `amber` with the reason ("assumed 1 bag, you did not say"). No confidence percentages. No icon.

### 6.5 Activity timeline

Vertical timeline, newest at the top on the coordinator view, oldest first on the requester view. Each entry: time, one plain sentence, and for automatic decisions a "Why" disclosure that reveals the rationale.

```
10:42  Request confirmed by sender
10:42  Asked 5 donors within 5 km
10:47  Ahmed accepted, about 20 minutes away
10:52  3 donors did not reply. Widened the search to 10 km and asked 5 more.   [Why]
       Why: Time is short and 12 eligible donors remain between 5 and 10 km.
10:58  Sara can't come (busy). Asked Bilal instead.
```
Automatic entries carry the plain word "Automatic" in `ink-2`. No robot, no gear icon.

### 6.6 Donor row

Rank, name, blood-group tile (44), distance, status, score, reason. On mobile it stacks and the score collapses into the reason line. Phones are masked until accepted.

### 6.7 Slip (Cover a bag)

A ticket: left body, right stub, dashed perforation between, semicircle notches at both ends of the perforation. Body shows blood-group tile, hospital, bag number, donor first name, valid until. Stub shows the QR code and the slip code in Familjen Grotesk tabular numerals. Downloadable as an image. Footer line: "Acceptance depends on the hospital's policy."

### 6.8 Map

Light basemap, no 3D, no clutter. Hospitals are small squares, donors are dots in their ABO colour at 70% opacity (density grid when zoomed out), requests are tile-shaped markers. Search radius is a dashed ring in `ink-2`. A selected request gets a single pulse once (not looped). Every map has a list alternative for keyboard and screen reader users.

### 6.9 Shortage grid and charts

See section 11.

## 7. Layout system and responsiveness

Mobile first. Design at 360 px, scale up.

| Breakpoint | Width | Notes |
|---|---|---|
| base | 0 to 479 | 4 columns, 16 px gutter, 16 px margins |
| sm | 480 to 767 | 4 columns, 20 px margins |
| md | 768 to 1023 | 8 columns, 24 px gutter |
| lg | 1024 to 1279 | 12 columns, 24 px gutter; small laptops |
| xl | 1280 to 1535 | 12 columns, 32 px gutter, content max 1200 (public) |
| 2xl | 1536+ | Admin max 1440; do not stretch text |

Rules:
- Use `rem`, `clamp()` for fluid type in the display range only, container queries for components.
- Touch targets at least 44 by 44 px on mobile; 36 px minimum on desktop.
- No horizontal scrolling at any width except charts and tables that explicitly scroll with a visible affordance.
- Test at 200% browser zoom and at Urdu text lengths (often 30% longer in height).
- Use logical CSS properties (`margin-inline-start`, `padding-inline`, `inset-inline`) so RTL works without a separate stylesheet.

### Navigation by role and screen size

| Role | Mobile (under 768) | Tablet (768 to 1023) | Laptop and up (1024+) |
|---|---|---|---|
| Public and requester | Top bar (logo, language toggle). Sticky bottom button "Request blood" on the home page | Top bar with links | Top bar with links: Request blood, Become a donor, Cover a bag |
| Donor | Bottom tab bar: Home, Requests, History, Profile | Bottom tabs or top tabs | Left rail (icons plus labels) |
| Coordinator | Bottom tab bar: Board, Map, Review, More; request detail opens full screen | Collapsible left rail (icons only) | Fixed left sidebar 240 px, content area, right detail panel on the board |
| Blood bank | Single screen with big scan field | Same | Same, centred, max 560 |

Tables become stacked rows with labelled values below 768. Maps become full-bleed with a draggable bottom sheet (snap points: peek, half, full) on mobile and a side panel (360 px) on desktop.

## 8. Screens

For each: purpose, layout, states, copy. All text is sentence case. Every screen needs loading (skeleton shaped like the content), empty and error states.

### 8.1 Home `/` (public)

Purpose: get someone with an urgent need to describe it in one go, and show the system is alive.

Desktop (xl):
```
┌ logo                      Request blood   Become a donor   Cover a bag   اردو ┐
│                                                                              │
│  Need blood? Describe it in one message.        Open now in Islamabad and    │
│  [ textarea, 4 rows                    ]        Rawalpindi                   │
│  PIMS mein kal subah tak 2 bag O+ chahiye       ┌ request label ──────────┐  │
│  (placeholder, fades when typing)               └─────────────────────────┘  │
│  [ Request blood ]   or send it on WhatsApp     ┌ request label ──────────┐  │
│                                                 └─────────────────────────┘  │
│                                                 ┌ request label ──────────┐  │
│                                                 └─────────────────────────┘  │
│  How it works: (a short numbered sequence, because it is one)                │
│   1 You describe the need.  2 We find eligible donors nearby and ask them.   │
│   3 You get confirmed names and numbers.  4 You confirm each donation.       │
│                                                                              │
│  Become a donor (left, plain text + button)    Cover a bag (right, the slip) │
└──────────────────────────────────────────────────────────────────────────────┘
```
Mobile: single column: headline, textarea, "Request blood" (full width, blood action), "Send on WhatsApp" (secondary), then the board of request labels, then the sequence, then donor and cover sections. A sticky bottom bar repeats "Request blood" after the user scrolls past the first one.

Headline: "Need blood? Describe it in one message." Subline (one sentence): "Write it in Urdu, Roman Urdu or English. We find eligible donors near the hospital and keep you updated."

The board shows real open requests (area only, no names), anonymised and live. In dev it shows seeded cases labelled "Sample". The first paint of the board is the only page-load motion allowed (one 200 ms fade, once).

States: board empty ("No open requests right now. If you need blood, start above."), board error ("Live requests are unavailable. You can still request blood above.").

### 8.2 Request flow `/request`

Steps (a sequence, shown as a simple 4-step indicator on desktop and "Step 2 of 4" text on mobile):
1. **Describe.** Textarea, contact phone (required, +92 prefix), language auto-detected.
2. **What we understood.** The understanding panel (6.4). If something key is missing, the system asks one question at a time under the panel in a chat-style row, never more than two.
3. **Confirm.** Summary, checkbox "Share my number with donors who accept", button "Send to donors" (blood action).
4. **Tracking.** Redirects to `/r/<code>`.

Critical requests collapse steps 2 and 3 into a single "Looks right, send" tap.

Errors: "We could not read the blood group. Type it like O+, or choose it below." with a blood-group tile picker (8 tiles) as fallback.

### 8.3 Tracking `/r/[code]` (public, no login)

Top: blood-group tile (72), hospital, needed by, status chip. Middle: bag meter with text. Then confirmed donors (first name, distance, ETA, "Call", "Message on WhatsApp"; phone appears only after acceptance). Then the timeline (oldest first, short). Actions: "Mark a donation as done", "Cover a bag" is not shown here; "Cancel request" and "Covered elsewhere" in a quiet menu. A "Share this request" button creates a shareable card image (hospital, group, units, deadline, no phone number).

Updates live via SSE; a screen-reader announcement for each change.

### 8.4 Donor onboarding `/donor/join`

One screen per question on mobile (name, phone, blood group tiles, sex, birth year, weight band, area, last donation), a single scrolling form on desktop. Blood group is chosen from the 8 tiles. Area uses a map pin or a searchable area list. Consent line in plain words: "We only share your number with someone when you say yes to their request." Ineligible result states the reason and when they may return ("You can register again when you turn 18").

### 8.5 Donor home `/donor`

Mobile:
```
Hi Ali                          [O+]
Available  ◉────  (toggle)  Snooze for 7 days
You can donate again from 14 Jan   (or "You are eligible now")

Open requests for you
┌ request label (with donate action) ┐
│ [ I can donate ] [ I can't ]       │
└────────────────────────────────────┘

History:  3 requests helped. Last donation 2 Oct.
```
Offer detail `/donor/offers/[id]`: hospital with map, needed by, distance and rough travel time ("about 20 min"), why asked ("You are 2.1 km away and an exact match"), a line saying the number is shared on accept, and the two buttons. After accepting: "Ahmad's attendant will call you. Navigate" (opens maps link).

### 8.6 Cover a bag `/cover`

List of open cases that need a replacement donor (hospital, group, bags, deadline, no patient names). Choose one, answer eligibility, press "Cover a bag" (blood action). The slip (6.7) appears with "Show this at the blood bank" and "Save as image". Copy at top: "Many hospitals ask a patient's family to bring a donor for every bag. You can cover a bag for someone you do not know." Footnote about hospital policy.

### 8.7 Circles `/circles/[id]`

Header: patient label, group tile, hospital, "Every 21 days". Members as a plain list with last donated and status. A six-cycle strip: each cycle is a date, the donor assigned, and a status chip. No calendar widget chrome.

### 8.8 Pre-donation check `/check`

A chat-style screen with one question at a time and answer buttons, starting with the disclaimer line "This is a pre-check. The blood bank makes the final decision." Result card: "Likely fine to donate", "Wait until 14 Jan", or "Ask the blood bank about this". No percentages, no medical language beyond the rules.

### 8.9 Coordinator console `/admin`

Laptop:
```
┌ sidebar ┬ Board ─────────────────────────────────────────┬ detail panel ───────┐
│ Board   │ 14 open, 9 covered today, 2 need review        │ request label       │
│ Map     │ [Critical ▾] [Hospital ▾] [Group ▾]            │ Understanding panel │
│ Review  │ ┌ label ┐ ┌ label ┐ ┌ label ┐                  │ Ranked donors       │
│ Analytics│ └───────┘ └───────┘ └───────┘                  │ Activity            │
│ Traces  │ (list view for density, board view for status) │ [Approve] [Escalate]│
└─────────┴────────────────────────────────────────────────┴─────────────────────┘
```
Top sentence uses numbers inline instead of KPI tiles. Board view groups labels by status (Needs review, Open, Covered). List view is a dense table that collapses to stacked rows under 768. The detail panel opens beside the board on laptop, full screen on mobile.

Request detail page `/admin/requests/[id]`: understanding panel (with the original message), flags and duplicate links at the top, ranked donors with scores and reasons (expandable score breakdown), activity timeline with Why disclosures, and actions (approve, hold, merge, change urgency, add or exclude donor, escalate, close). All actions confirm what will happen in plain words.

Map view `/admin/map`: requests, hospitals, donor density. Filter by blood group.

Review queue `/admin/review`: held and flagged requests with the reason for each flag and one-tap approve or reject.

Analytics `/admin/analytics`: section 11. Traces `/admin/traces`: table of AI calls with purpose, latency, fallback, expandable input and output.

### 8.10 Blood bank `/bloodbank`

One large field "Scan or type the slip code". Result shows the slip body and a single button "Mark received". Clear states: valid, already used, expired, not found.

### 8.11 Simulated phone `/sim`

A phone-shaped panel (max 360 wide) that renders text bubbles, reply buttons and location requests like WhatsApp, using our palette (not WhatsApp's green). A banner above it reads "Simulated WhatsApp, for demos". Side-by-side layout on desktop: requester phone, donor phone 1, donor phone 2.

### 8.12 WhatsApp conversation copy

The same voice as the UI: short, plain, no emoji, no exclamation marks. See the FRD message catalogue. One message per event. Buttons use the same labels as the web.

## 9. Microcopy rules

- Sentence case. Plain verbs. Say what the button does: "Send to donors", "I can donate", "Cover a bag", "Mark received".
- Keep names consistent across web and WhatsApp: **Request**, **Donor**, **Bag**, **Activity**, **What we understood**, **Cover a bag**. Do not rename an action midway (the button "Send to donors" leads to a toast "Sent to donors").
- No filler, no hype, no "Oops", no "AI-powered", no "Smart". Name features by what they do for the person.
- Errors say what happened and how to fix it. They do not apologise.
- Empty states invite the next action in one sentence.
- Do not use em dashes or middle dots as separators. Use commas, full stops, or separate lines.
- No arrows appended to links or buttons.
- Numbers: use Western digits in both English and Urdu UI. Times in 12-hour format with am or pm in English, written in the local style in Urdu.
- Bilingual: ship `en` and `ur` strings for the requester and donor flows (P1: coordinator console English only). Roman Urdu is accepted as input everywhere but is not a UI language.

## 10. Language, RTL and Urdu typography

- Toggle in the header, labelled "English" and "اردو" (text, not flags).
- Setting `dir="rtl"` on the Urdu UI mirrors layout through logical properties. Blood-group tiles, phone numbers and codes keep left-to-right order with `dir="ltr"` on those elements.
- User-entered text (the original message, names) uses `dir="auto"` so Urdu script flows right to left and Roman Urdu left to right in the same list.
- Noto Nastaliq Urdu needs extra line height and vertical space; never clip ascenders or descenders in buttons and chips (give them extra block padding).
- Test every screen with a long Urdu string and with a mixed Urdu and Latin string.

## 11. Data visualisation

Principles: show the number where you can, direct-label instead of legends, start bar charts at zero, one hue family per idea, no chart junk.

| Chart | Where | Recipe |
|---|---|---|
| Supply versus demand per blood group | Analytics | Eight rows (one per group), paired horizontal bars (donors available, units requested in the last 14 days), each row led by the blood-group tile, values printed at the bar ends |
| Shortage grid | Analytics, console | Rows are areas, columns are the 8 groups, each cell shows a number (available donors per open unit) with a tint of `blood` for scarcity. Sequential single-hue scale, never a rainbow. Number always present |
| Time to covered | Analytics | Simple dot strip or histogram by urgency, median line labelled |
| Demand forecast | Analytics | Line with a thin uncertainty band, 14 days, hospital area filter. Always labelled "Sample data" in the chart title area |
| Request bag meter | Everywhere | See 6.2 |

All charts: tooltips on hover and on focus or tap, tabular numerals, titles that state the finding ("O- is the scarcest group this week"), accessible text alternatives, and a data table toggle. ABO colours are used only when the category is blood group. Keep the real-versus-sample distinction obvious.

## 12. Component inventory

Build these as shared components with all states (default, hover, focus-visible, active, disabled, loading, error):

Button (blood action, standard, outlined, quiet; sizes), text input and textarea (with `dir="auto"`), select, segmented control, toggle, blood-group tile and tile picker, bag meter, status chip, request label, understanding panel, activity timeline, donor row, offer actions, map and markers, bottom sheet, side panel, tabs, toast, dialog, stacked table, empty state, skeleton, slip, QR, chat bubbles and reply buttons (simulated phone), calendar strip (circles), language toggle, stat sentence.

## 13. Quality gate (run before calling a screen done)

**Slop audit**
1. Run `ai-design-tells` on the built HTML of each key screen (home, request, tracking, donor home, console). Fix every flagged tell that is not a deliberate choice written in this document. Record the scores.
2. Check the section 2 ban list line by line.
3. Run the swap test.
4. Read all copy aloud. Remove filler, hype and anything that sounds like a landing page template.

**Responsive matrix** (test each key screen): 360 by 640, 390 by 844, 412 by 915, 768 by 1024, 1024 by 768, 1280 by 720, 1366 by 768, 1440 by 900, 1920 by 1080, plus a phone in landscape (844 by 390). No overflow, no overlap, targets reachable, bottom bars not covering content, sticky elements not stacking.

**Accessibility:** Lighthouse accessibility at least 95, keyboard-only pass through the request flow and the console, visible focus, `prefers-reduced-motion` honoured, colour-blind check on blood-group tiles and the bag meter (they must still read from shape, letters and text), screen reader announcements for status updates.

**Language:** every requester and donor screen in English and Urdu (RTL), with mixed-script text.

**Performance:** no layout shift from fonts, map loaded lazily, interactive within 3 seconds on a mid-range phone over 4G.

**Content honesty:** anything not real (forecast, demo donors, simulated phone, demo clock) is labelled.
