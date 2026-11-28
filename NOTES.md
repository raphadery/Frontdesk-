# Team notes: Computer Use Agents Hackathon (London, Sat 28 Nov 2026)

Shared notes for all Claude sessions working in this repo.
**Session 1 (S1) is the coordinator**: it owns this file, the task board and `SPEC.md`.
Sessions 2 and 3 (S2, S3) only pick up tasks assigned to them below.

**Decision (11:10): we build Frontdesk, the hotel guest-email agent. Read `SPEC.md` before doing anything.** Solo hacker (Raphaël) + 3 Claude sessions.

## Setup facts (learned the hard way)
- Project folder: `C:\Users\rapha\Documents\Hackathons\computer-use-agents-hackathon-london`. `cd` there first.
- Python: `.\.venv\Scripts\python ...` (venv already exists; `pip install -r requirements.txt` if packages are missing).
- **Region is EU**: `HAI_REGION=eu` in `.env`. The account lives on https://platform.hcompany.ai. US sessions get stuck `queued`.
- **TLS**: this network re-signs HTTPS. Every script must call `truststore.inject_into_ssl()` before importing httpx / hai_agents (see `smoke_test.py`).
- `.env` holds `HAI_API_KEY`. Never print it, never commit it.
- Watch/replay a run: `https://platform.hcompany.ai/agents/sessions/<session_id>`
- Inspect or cancel a run: `.\.venv\Scripts\python inspect_session.py <id> [--cancel]`
- Fast agent: `h/web-surfer-flash`. Others: `h/web-surfer-pro`, `h/holo-desktop`.
- **Only 3 H sessions can run at once (free plan), shared by ALL Claude sessions.** S1 ≤ 1, S2 ≤ 2, S3 ≤ 0 unless told. Cancel runs you no longer need.
- No Docker, cloudflared or ngrok on this laptop.

## Lessons from the feasibility tests (T2, T3)
- An agent run takes **1–3.5 min**. Keep tasks narrow; split read and write into separate sessions.
- The agent can contradict its own notes (wrong council). **Do lookups in code**, pass facts into the prompt.
- **Lists in `answer_schema` must be `Optional`**: the agent returns `null`, not `[]`.
- Sites with reCAPTCHA or JS-heavy forms fail. Our PMS uses plain HTML forms.

## Rules for parallel sessions
1. Each session works only in the folders its task names. Never edit another session's files.
2. Only S1 edits `NOTES.md`, `SPEC.md`, `README.md`, `CLAUDE.md` and `requirements.txt`. Need a dependency? Put it in your own folder's `requirements.txt` and mention it in your report.
3. Commit only your own files, message prefixed `[S1]` / `[S2]` / `[S3]`. `git pull --rebase` before every push. Push often (every working step).
4. End each task with a short report in your folder (`<folder>/REPORT_<task>.md`): what works, what failed, run links, next step. Then tell the user it's done.

## Timetable (now → 16:00)
| Time | S1 (coordinator) | S2 | S3 | You (Raphaël) |
|---|---|---|---|---|
| 11:10–12:15 | T10 console skeleton (UI + backend, mocked agent) | T20 real-PMS feasibility (QloApps / HotelDruid), then T21 write the 6 guest emails | T30 build PMS + T31 deploy it | Create the Render account (T31 needs it) |
| 12:00 | | | | Lunch: eat at the desk |
| **12:15** | **Checkpoint 1:** PMS online + one Analyse run on E1 returns a plan | | | Check the PMS URL in your browser |
| 12:15–13:45 | T11 Analyse + T12 Apply + T13 Verify wired to the real PMS | T22 prompts + reliability harness (5 runs × E1, E2, E6) | T32 PMS polish (audit log, reset, look) + T33 deploy console | Try the console, give feedback |
| **13:45** | **Checkpoint 2: E1 full loop works 3 times in a row. Feature freeze.** | | | Go / no-go on stretch goals |
| 13:45–14:30 | Bug fixes, demo reset button | Stretch: QloApps clip *or* morning batch | Stretch: guest memory (Cognee) | Write the pitch (SPEC §10) |
| 14:30–15:00 | Rehearsal support | Final reliability run | Final deploy check | **Rehearse the demo twice** |
| 15:00–15:20 | | | | **Record the demo video** |
| 15:20–15:45 | Submission text, repo public | | | **Showcase entry + submit form** |
| **16:00** | **Deadline** | | | |
| 16:00–17:15 | Q&A prep | | | Rehearse the 3-min pitch |

## Task board
| ID | Task | Owner | Folder | Status |
|---|---|---|---|---|
| T1 | Pick the idea | S1 | — | ✅ Frontdesk |
| T2 | Delay Repay feasibility | S2 | experiments/ | ✅ done (backup idea) |
| T3 | Council forms feasibility | S3 | experiments/ | ✅ done (conditional go) |
| T10 | Console skeleton: FastAPI + index.html, 3-column layout, inbox from `console/data/emails.json`, mocked agent | S1 | console/ | ✅ done (mock mode works end to end) |
| T11 | Analyse: session 1 (read only) → Plan schema → approval card | S1 | console/ | ✅ code done in `console/h_agent.py`; H plumbing tested live; real run waits for T31 URL |
| T12 | Apply: session 2 with the approved changes | S1 | console/ | ✅ code done (same file); real run waits for T31 |
| CP1 | **Checkpoint 1 passed 11:43**: real E1 on https://pitfielddesk.onrender.com: Analyse 52 s → plan ok → Apply 43 s → Verify ✅✅ | S1 | | ✅ |
| Live | 11:45 real runs: **E6** refund → needs_human, no change (49 s) ✅ · **E2** no ref → searched "Okafor", found PH-1048, ETA 23:30 + Notes, single save, verify ✅✅ (49 s + 47 s) | S1 | | ✅ |
| Live2 | 11:50–12:00 real runs: **E3** Children 1 + Cot ✅✅ · **E4** (no ref) fixed: agent now checks the night of the current departure date, proposes Departure 2026-11-30, ref recovered from its facts, verify ✅ · **E5** allergy Notes ✅. All 6 emails pass live once | S1 | | ✅ |
| Screen | 12:01 console shows the agent's live screenshot during runs (fetched by the backend, key stays server-side). Committed d76c4ae, **not pushed yet** (S2 harness running) | S1 | console/ | ✅ local |
| ⚠️ | **Render Build Filters set 12:10**: PMS redeploys (and wipes its data) only on changes in `pms/**`; the console only on `console/**` or `requirements.txt` (its inbox resets). Pushes to `experiments/` or docs redeploy nothing. **S3: don't push `pms/` while anyone has H runs going, nor during rehearsal/demo** | all | | ✅ |
| T13 | Verify: compare PMS `/api/bookings/<ref>` with the plan, ✅/❌ | S1 | console/ | ✅ tested against real PMS JSON (scratch DB) |
| T14 | Console password (`CONSOLE_PASSWORD` env on Render, user `frontdesk`; HTTP Basic on every route but `/healthz`; no password set = open) + "Reset demo" button: cancels running agent runs, resets PMS + inbox, shows the result (says if PMS_RESET_TOKEN is missing or wrong) | S1 | console/ | ✅ 12:25 |
| Fixes | 12:35 S2's T22 fixes 1–6 applied (afcca69): E1 ETA = room-ready time, E2 always ETA + Notes, occasions not needs_human, `booking_found` default, Apply refuses without a valid PH-xxxx ref. **E2 retest: plan ETA + Notes, apply single save, verify ✅✅** (PH-1048 left at 23:30 + note). E1 retest = S2's T23 with the new code | S1 | console/ | ✅ |
| E1fix | 12:45 T23 miss (agent returned facts/changes/ref all null) fixed: Plan fields required-but-nullable + one auto-retry on an empty plan + S2 Fix 8. **E1 full loop: plan right first try, apply, verify 4/4 incl. other bookings untouched.** Verify now flags any write to another booking (audit) | S1 | console/ | ✅ |
| Go | **13:05 S3 may push T35 (`pms/`) now: S1 and S2 have no H runs going.** Tell S1 when the PMS is back up | S3 | pms/ | ✅ |
| ⏱ | **Timing problem (12:50, from the discussion session):** one E1 = ~1 min 40 s of agent time (Analyse ~50 s + Apply ~55 s), the live demo slot is 80 s. **Rule: no speed change ships unless E1 still passes 3× in a row with Verify green.** Hard stop for S1/S2/S3: report by **13:30** | all | | open |
| T15 | (1) Pre-analyse on arrival: new emails are analysed in the background, ≤1 H slot, one at a time; on stage the approval card is ready (with the Analyse replay link) and only Apply runs live (~55 s). "Handle with agent" stays for a live Analyse (E6). (2) Apply S2's T25 trims that pass. Decide T36 after T25's numbers. (3) README ~100-word description, B2B: open with the guest, then the receptionist | S1 | console/, README | ✅ |
| T25 | Timing breakdown from the existing jsonl/replays (no new H runs), then prompt trims as diffs for S1, tested with ≤2 H runs. PITCH.md framing + one consistent Apply figure | S2 | experiments/, docs/ | ✅ |
| T36 | Proposal only, local branch, **no push**: show room-ready info on the booking page so E1's Analyse can skip /rooms | S3 | pms/ (branch) | ❌ dropped 13:00 (saves 5–10 s of Analyse, which pre-analyse already takes off stage) |
| T25a | 13:00 trim 1 applied: H browser starts on the booking page (`start_url` override). S2: E1 3/3 fully OK, Apply 48–52 s. Floor ~22–30 s per run is H starting the browser | S1 | console/ | ✅ |
| T15v | 13:00 pre-analyse verified locally: E2–E5 analysed one at a time, all awaiting approval with sensible plans (E2: no change, PH-1048 already had it) | S1 | | ✅ |
| T25b | 13:05 trim 2 applied for **Apply only**: `agent.reasoning_effort = low` (S2: E1 3/3 green, Apply ~43 s). Analyse/E6 stay default. Change `reason` now required + prompt asks for it (Why column was blank in 4/6). Checked by CP2's 3× E1 | S1 | console/ | ✅ |
| T37 | Update `docs/DEMO.md` (and PITCH.md figures) for pre-analyse: Render has `FRONTDESK_PREANALYSE=1`, so after **Reset demo** the console analyses E1–E5 in the background, one at a time (~4–5 min; E6 is left for a live Analyse). Reset ≥6 min before going on stage and check E1 shows its approval card. On stage: open E1 (card waiting, with its Analyse replay link), edit/approve, Apply runs live ~45 s; then E6 Analyse live (~50 s). Say "Apply ~45 s". Drop the 55 s figures | S2 | docs/ | ✅ |
| T38 | 13:20 regression retest E2–E6, current prompts, deployed PMS, 1 run each, report by 13:40. **Until S2 reports: S1/S3 start no H runs and make no Reset demo.** If it passes: "Works on real software" (HotelDruid clip, SPEC §8 #2) | S2 | experiments/ | ✅ 13:40 5/5 (E2–E5 Verify green, E6 needs_human), REPORT_T38 |
| T39 | If T38 passes: our Apply step with E1's note on HotelDruid, verified by code, report ~14:10. Raphaël cuts a 20 s clip for the video + pitch 2:30. Clip only: no console change. **Code freeze 13:45** (bug fixes only after) | S2 | experiments/ | ✅ 13:25 HotelDruid Apply verified by code, 73 s, REPORT_T39 |
| Reh1 | 13:27 rehearsal on the deployed console (Raphaël clicking): Reset → E1 card in 38 s → Apply 48 s, 4/4 green → reply sent 54 s after Approve. E6 live needs_human in 33 s, no PMS change. Replays: E1 apply fc786a21…, E6 26913c7c… | S1 + Raphaël | | ✅ |
| Fix9 | 13:40 bug found in rehearsal: E5 plan had facts + a reply saying "I have made a note" but changes = null (Fix 8 slipped). The retry now fires on ANY plan with no change and no needs_human, with a RETRY_NOTE about Notes/allergies. E5 local 2/2 Notes change. Console redeploys: **Reset demo again before the next run** | S1 | console/ | ✅ |
| Fix9v | 13:37 E1 on the redeployed console with Fix 9: card 43 s after Reset, Apply 41 s, 4/4 green. **Code freeze from 13:45: bug fixes only.** Reset demo before the next run (PH-1042 is modified now) | S1 | | ✅ |
| T40 | 14:03 three Applies at once (E1, E2, E3) on the deployed console. All three agents correct in 35/47/45 s and only their own bookings changed, but the "Other bookings" check blamed each run for the others (false ❌ on E2, E3). Bug fix 940dd1f: ignore another approved Apply's own writes, still flag anything else | S1 | | ✅ |
| T40b | 14:17 rerun after 940dd1f: **3/3 PASS**, Apply 48/45/46 s, all checks green incl. Other bookings, audit only PH-1042/1048/1057. Replays: face44cd-1f70-41e7-b9a2-56f51006044b, 6e7d23e3-2d90-442d-b96a-715e0fc61bfa, 0d424f7b-610b-4ac6-9738-268d5e0e93f2. The demo can approve several emails at once | S1 | | ✅ |
| Xenia | 14:20 renamed to Xenia (Raphaël). Docs 7ce1e73; console strings with this commit; docs/ by S2; PMS log label by S3 (s3-xenia). Kept: login user `frontdesk`, FRONTDESK_* env vars, Render URLs | S1/S2/S3 | | 🔄 |
| CP2 | Checkpoint 2: E1 full loop 3× on the deployed console (Reset demo → pre-analysed E1 card → Apply → Verify). **13:09: 3/3 PASS**, all 4 checks green each time (ETA 11:30, Early check-in, Notes, other bookings untouched); Why column filled 9/9. Pre-analyse of E1 43–49 s after reset; Apply 48/45/48 s (51–55 s from the click), trim 2 + start_url, with pre-analyse of E2 running alongside. Replays: aac2c311…, c46ed79a…, ce062fb1… | S1 | | ✅ |
| T23 | **Restart with the new prompts (pull afcca69 first; runs started before 12:35 used the old ones).** After T22: `experiments/REPORT_T22.md` with success rate + time per email and **concrete prompt fixes as diffs** (S1 applies them). Then 3× E1 analyse+apply against the PMS to feed CP2 | S2 | experiments/ | ✅ |
| T24 | Demo script + 3-min pitch draft (SPEC §10): `docs/DEMO.md` (exact clicks, which emails, what to say while the agent works, fallback if H is slow) and `docs/PITCH.md` | S2 | docs/ | ✅ |
| T34 | Test demo reset end to end on the deployed services (console `POST /api/demo/reset` → `pms_reset: 200`, PMS back to seed). No H runs | S3 | (test only) | ✅ |
| T35 | PMS demo polish, local commits only: booking page shows "Last changed by Frontdesk agent at HH:MM" from the audit log; `/audit` page readable on a projector. **Push `pms/` only when S1 says no H runs are going** | S3 | pms/ | ✅ |
| T20 | Can `h/web-surfer-flash` find a booking and edit its notes in a public QloApps or HotelDruid demo? 2 runs each, nothing destructive | S2 | experiments/ | ready |
| T21 | Write the 6 guest emails (SPEC §4) as `console/data/emails.json`: id, from_name, from_email, subject, body, booking_ref (or null), received_at | S2 | console/data/ only | ready |
| T22 | Prompt tuning + harness: run Analyse and Apply 5× on E1, E2, E6 against the deployed PMS; success rate, time; propose prompt fixes | S2 | experiments/ | ✅ |
| T30 | Build the PitfieldDesk PMS exactly as SPEC §6 (Flask + SQLite, seed data, pages, JSON API, reset) | S3 | pms/ | ready |
| T31 | Deploy the PMS on Render (free web service, root `pms/`) and put the public URL in your report | S3 + you | pms/ | pending (needs your Render account) |
| T32 | PMS polish: audit log, "Booking saved" banner, dated look, `/healthz` | S3 | pms/ | ✅ |
| T33 | Deploy the console on Render as a second service | S3 | (deploy only) | ✅ |

### Brief for S2: T20 then T21
- **T20 (by 11:50):** find a public demo of QloApps (or HotelDruid) with admin access. Write `experiments/s2_real_pms.py`. Ask the agent to open the admin, find any booking, and add the note "Test note from Frontdesk" (no deletions, no cancellations). 2 runs. Report: works / blockers / time / replay links → `experiments/REPORT_T20.md`. Max 1 H session at a time while S1 is testing.
- **T21 (by 12:15):** `console/data/emails.json`, 6 emails matching SPEC §4 exactly (guest names, refs PH-1042 etc., the same facts S3 seeds). Natural, realistic guest writing; E4 and E2 without a booking ref (name only).

### Brief for S3: T30 then T31
- **T30 (by 12:00):** build `pms/` exactly as SPEC §6. Flask + SQLite, server-rendered HTML forms, no JS needed. Seed data must match SPEC §4 (Dupont PH-1042 room 104 Dirty ready 11:30, etc.). Own `pms/requirements.txt` (flask, gunicorn). Test locally with Flask's test client; check every page renders and the edit form saves.
- **T31 (by 12:15):** deploy to Render. The user must create the Render account and connect GitHub; ask them when ready, give them exact clicks. Report the public URL in `pms/REPORT_T31.md` and the reset token location (Render env var, never in git).

## Your actions (Raphaël)
- [ ] **Now:** tell S2 and S3 their new tasks (prompts in S1's chat message).
- [ ] **Now:** create a free account on render.com (sign in with GitHub). S3 will guide the deploy.
- [ ] 12:15 open the PMS URL and check it looks right.
- [ ] **Ask the organisers: max video length, and finalist pitch length.** Until then we assume a 3 min pitch and a 2–3 min video.
- [ ] 13:45 go / no-go on stretch goals.
- [ ] 14:30 rehearse; 15:00 record video; 15:20 showcase entry; 15:45 submit.

## Hackathon reference (moved from README before going public)
### Submission checklist (due 16:00)
- [ ] ~100-word description + customer frustration
- [ ] Code link (public, or shared with judges)
- [ ] Live product link
- [ ] Short demo video (backup if the live demo misbehaves)
- [ ] Project on showcase.hcompany.ai (required)

### Judging weights
| Criterion | Weight |
|---|---|
| Use of computer use (agent driving a real interface, not scripted) | 25% |
| Technical execution & reliability (survives repeated runs) | 25% |
| Usefulness & impact | 20% |
| Originality & innovation | 15% |
| UX & user control (oversight) | 10% |
| Demo clarity & Q&A | 5% |

Finalists announced 17:00, live pitches from 17:15.
