# SPEC: Frontdesk (working name)

> An agent for independent hotels. It reads guests' emails, makes the changes in the hotel's booking software
> the way a receptionist would, and drafts the reply. Nothing is changed or sent until the receptionist approves.

Solo build. Computer Use Agents Hackathon, London, 28 Nov 2026. Submission due **16:00**.

---

## 1. Problem
- Independent hotels run booking software (a "PMS": property management system) with no API, or one only big chains can pay for.
- Receptionists spend a large part of the day on guest emails: *"Can we arrive early?"*, *"We'll arrive late"*, *"Can we add a cot?"*, *"Can we stay one more night?"*.
- Each email means: find the booking, check the room or availability, edit the booking, write the reply. All by hand, all copy-paste.
- Origin story: Raphaël's sister studied hospitality at Institut Lyfe (formerly Institut Paul Bocuse), worked in hotels in Évian, and is about to work in Thailand. She did these emails by hand every day.

Existing tools (Mews, Cloudbeds, Duve) only send **template emails**. They don't read free-form replies and act in the booking software. That is our gap.

## 2. Users
- **Receptionist** at an independent hotel (main user): approves or edits what the agent proposes.
- **Guest** (indirect): gets a fast, personal, correct answer.

## 3. The core loop (must work by 13:45)
```
Guest email arrives in the Frontdesk console
  → [Analyse]  Agent session 1 (READ ONLY) opens the PMS, finds the booking,
               checks room status / availability, returns a structured PLAN:
               proposed field changes + draft reply + "needs a human?" flag
  → Console shows the PLAN as an approval card: Approve / Edit / Reject
  → [Apply]    Agent session 2 makes exactly the approved changes in the PMS
  → [Verify]   Console reads the PMS's JSON API and ticks each change ✅ / ❌
  → [Send]     Reply moves to "Sent" (simulated outbox)
```
Design rules from the feasibility tests (S2/S3):
1. **Keep each agent task narrow.** Runs take 1–3.5 min, and long multi-step tasks drift. Read and write are separate sessions.
2. **Do deterministic work in code, not in the agent.** The console extracts the booking ref or guest name from the email (regex) and passes it to the agent.
3. **Every list in an `answer_schema` is `Optional`.** The agent returns `null` for empty lists.
4. **Verify in code after every write** (the PMS's JSON API). The agent saying "done" is not proof.

## 4. Demo scenarios (seeded data)
| # | Guest email | Agent must… | Shows |
|---|---|---|---|
| E1 | Claire Dupont, PH-1042: "Could we check in at 11am? It's our anniversary." | Check room 104 in the housekeeping grid (ready 11:30), set ETA 11:30, add note "anniversary", tick early check-in | **Main demo**: read + check + write |
| E2 | Mr Okafor: "Our flight lands late, we'll arrive around 23:30." | Set ETA 23:30, add note "late arrival, reception closes 22:00, key safe" | Simple write |
| E3 | Ms Patel: "We're bringing our 1-year-old, could we have a cot?" | Children 0→1, tick "cot" | Several fields |
| E4 | Mr Novak: "Could we stay one more night?" | Check the availability page for that night and room type; if free, move departure +1 day | Reasoning across 2 pages |
| E5 | Ms Rossi: "My husband has a severe nut allergy." | Add allergy note | Simple write |
| E6 | Mr Grant: "I want a full refund, your website was misleading." | **Make no change.** Set `needs_human=true` with a reason | Safety / user control |

Demo day plan: E1 runs **live**. E6 shown live or cached (the "agent knows its limits" moment). Other scenarios are pre-run, with replay links.

## 5. Architecture
```
┌──────────────── Frontdesk console (console/) ────────────────┐       ┌──── H Agents API (EU) ────┐
│ FastAPI + one HTML page                                      │──────▶│ h/web-surfer-flash        │
│ Inbox · Approval card · Live step log · Watch-live link      │◀──────│ cloud browser drives PMS  │
│ Verify step reads PMS JSON API                               │       └───────────┬───────────┘
└──────────────────────────────────────────────────────────────┘                   │ clicks/types
                │ GET /api/bookings/<ref> (verify)                                 ▼
                └─────────────────────────────────────────▶ ┌──── PitfieldDesk PMS (pms/) ────┐
                                                            │ Flask + SQLite, PUBLIC URL      │
                                                            │ old-style HTML forms            │
                                                            └─────────────────────────────────┘
```
- **The PMS must be online at a public HTTPS URL.** H's cloud browser cannot reach localhost.
- The console can run on the laptop for the demo (it only calls out). Deploy it too for the "live product" link.

## 6. Component A: PitfieldDesk PMS (owner: S3, folder `pms/`)
A stand-in for a typical 2000s hotel PMS: "PitfieldDesk v3.2", hotel "The Pitfield, London N1". Plain server-rendered HTML forms, **no JavaScript needed to render or submit** (agent reliability). Dated look (grey tables, small buttons) but readable.

Pages (for the agent; humans see the same):
| Path | Content |
|---|---|
| `/` | Today's arrivals and departures + nav bar: Bookings · Rooms · Availability |
| `/bookings` | Table: Ref, Guest, Arrival, Departure, Nights, Room, Status. Search box (name or ref), GET form |
| `/bookings/<ref>` | Detail + **edit form**: guest name, email, phone, adults, children, room type, room no., arrival date, departure date, **ETA (HH:MM)**, checkboxes (early check-in, late checkout, cot, extra bed), **notes** textarea, `Save booking` button → POST, redirect back with a "Booking saved" banner |
| `/rooms` | Housekeeping grid: room no., type, floor, status (Clean / Dirty / Inspected / Occupied), "ready at" time |
| `/availability?date=YYYY-MM-DD` | Rooms free that night, grouped by room type |

Machine API (for the console only, not for the agent):
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/bookings` | all bookings as JSON |
| GET | `/api/bookings/<ref>` | one booking as JSON (field names = form field names) |
| GET | `/api/audit?since=<iso>` | change log: time, ref, field, old, new |
| POST | `/api/reset` | header `X-Reset-Token: $RESET_TOKEN` → restore seed data (before every demo run) |
| GET | `/healthz` | `ok` (wake-up ping; free hosting sleeps) |

Seed data: 20 rooms (101–110 Double, 201–206 Twin, 301–304 Family), ~25 bookings around 28 Nov – 5 Dec 2026, including the 6 scenario guests in §4 with emails and states matching their scenario. E.g. Dupont PH-1042 arrives 28 Nov, **room 104**, status Dirty, ready 11:30. Novak's room type must have **one free room** on the extra night.

Deploy: Render free web service (`gunicorn app:app`, root dir `pms/`), env `RESET_TOKEN`. Seed on startup if the DB is missing.

## 7. Component B: Frontdesk console (owner: S1, folder `console/`)
FastAPI backend + a single `index.html` (vanilla JS, no build step).

Screen layout: **left** inbox (guest emails, status chip: New / Analysing / Awaiting approval / Applying / Done / Needs human). **Centre** the selected email and the **approval card**: booking found, a table of proposed changes (field · current → proposed · reason), editable draft reply, buttons **Approve & apply** / **Reject**. **Right** live agent panel: step log (polled from the session's `changes`), elapsed time, **Watch live** link (Agent View), then ✅/❌ per verified change.

Backend endpoints:
| Method | Path | Does |
|---|---|---|
| GET | `/api/emails` | seeded guest emails (`console/data/emails.json`) + state |
| POST | `/api/emails/{id}/analyse` | start session 1 (read only), return `session_id` |
| GET | `/api/sessions/{sid}` | status, latest steps, plan when done |
| POST | `/api/emails/{id}/apply` | body = approved (possibly edited) plan → start session 2 |
| POST | `/api/emails/{id}/verify` | compare PMS JSON with the plan → per-change ✅/❌ |
| POST | `/api/emails/{id}/send` | move reply to Sent |
| POST | `/api/demo/reset` | call PMS reset + clear console state |

Plan schema (session 1's `answer_schema`):
```python
class Change(BaseModel):
    field: str            # PMS form field label, e.g. "ETA"
    current: str | None
    proposed: str
    reason: str
class Plan(BaseModel):
    booking_ref: str | None
    booking_found: bool
    facts: list[str] | None          # what the agent checked, e.g. "Room 104 ready at 11:30"
    changes: list[Change] | None
    draft_reply: str
    needs_human: bool
    needs_human_reason: str | None
```
Session 2 prompt: "Open booking <ref> in PitfieldDesk at <url>. Make exactly these changes, nothing else: <list>. Click Save booking. Confirm the green 'Booking saved' banner." Answer schema: `applied: list[str] | None`, `problems: list[str] | None`.

Agent: `h/web-surfer-flash`. Switch to `h/web-surfer-pro` only if success < 4/5 on E1.

## 8. Stretch goals (only after Checkpoint 2 passes)
1. **Morning batch:** "Prepare today's arrival emails". Agent reads today's arrivals in the PMS, the console drafts personal pre-arrival emails, approve all.
2. **Works on real software:** a 20-second clip of the same Apply step on a public QloApps / HotelDruid demo (S2 tests feasibility).
3. **Guest memory (Cognee, sponsor):** remembers preferences across stays ("always asks for a quiet room").
4. Real email sending (Gmail) instead of the simulated outbox.

## 9. Risks and fallbacks
| Risk | Fallback |
|---|---|
| Agent too slow on stage (>2 min) | Narrow prompts; pass the ref; pre-run all but E1; show replay links |
| Agent edits the wrong field | Verify step shows ❌, and the receptionist sees it: that's the user-control story. Reset and rerun |
| H queue stalls (seen on US region) | EU region; pre-recorded demo video; cached plans |
| Render free tier asleep | `/healthz` ping 2 min before demo |
| PMS data dirty after rehearsals | `/api/reset` before each run |
| Agent View link needs login | Open it on the laptop already signed in to platform.hcompany.ai |

## 10. Pitch (3 min)
1. **0:00 Story (30 s):** "My sister trained at Institut Lyfe, formerly Paul Bocuse, one of the best hospitality schools in the world, and worked in hotels in Évian. Every day: the same guest emails, find the booking, check the room, edit it, reply…" (Use her real numbers: see §11.)
2. **0:30 Problem (20 s):** independent hotels have no API, or one only big chains can pay for, so integrations skip them.
3. **0:50 Live demo (80 s):** E1 Dupont, live. Show the agent clicking in the PMS, then the approval card, Approve, verified ✅.
4. **2:10 Safety (20 s):** E6 refund → "needs a human", no change made.
5. **2:30 Impact + vision (30 s):** minutes saved per email × emails per day; works on any PMS because it uses the screen (QloApps clip if done).

## 11. Ask the sister (real data for the pitch and Q&A)
**13:40: she is unreachable today. Only Q3 is answered (OPERA Cloud). Use the hedged lines ("dozens a day, a few minutes each"), never invented figures.**
1. How many guest emails per day did reception handle, and how long did each take?
2. What were the 5 most common requests?
3. Which booking software did the hotels use (Opera, Mews, Protel, something older)? Did it have an API?
   **Answer (13:15): mostly OPERA Cloud (Oracle), a web app, which is the kind of screen the agent drives. OPERA does have an API (OHIP, a paid integration platform), so never say "OPERA has no API" and never claim we ran on OPERA. Say: "no API, or one only big chains can pay for".**
4. What would she never let an agent do alone?
5. Would she use this? Can we quote her?

## 12. Submission checklist (by 15:45)
- [ ] ~100-word description + customer frustration (draft in README)
- [ ] Repo public, or shared with judges
- [ ] Live product link (deployed console + PMS)
- [ ] Demo video (2–3 min, recorded 15:00)
- [ ] Project on showcase.hcompany.ai (**required**)
