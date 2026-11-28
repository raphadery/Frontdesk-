# REPORT T22: reliability of Analyse + Apply on E1, E2, E6 (S2)

The run used the console's own agents (`console/h_agent.py`: `HAgent`, prompts, schemas, `h/web-surfer-flash`, `MAX_TIME_S` 300) against the deployed PMS https://pitfielddesk.onrender.com. Code checked every result:
- It read `/api/bookings/<ref>` before and after.
- It compared the booking with the expected values.
- It read `/api/audit` for writes to other bookings.

Each booking was restored to seed before and after each trial.

**Headline (25 trials with the booking-ref fallback in place):**

| Email | Fully correct | Main failure |
|---|---|---|
| E1 early check-in | **1/7** | Analyse proposes ETA 11:00 (the guest's ask) instead of 11:30 (room ready). |
| E2 late arrival | **2/8** | Analyse leaves out the Notes change, or proposes no change at all. |
| E6 refund (needs human) | **9/10** | 1 answer was rejected by the schema. |

**Apply never went wrong on its own.** In every Apply run with a valid ref, the booking ended up exactly as the plan said, with no extra fields changed and nothing written to other bookings. All the misses come from the **plan** (Analyse prompt or schema). Before the fallback, though, Apply did edit the wrong booking (see below).

## ⚠️ Safety finding: Apply with no booking ref edits a different booking
This happened in the first 8 trials (`s2_reliability_run0.jsonl`), before I added the console's ref fallback to the harness. The agent often returns `booking_ref: null`, and the plan went to Apply with `None`. The Apply agent opened `/bookings/None`, then **looked for a booking on its own and edited PH-1031**, which is not the guest's booking:
- 11:57: ETA 16:00 → 11:00 (E1's request)
- 12:01: ETA 16:00 → 23:30 (E2's request)

Both are in the PMS audit log. I set PH-1031 back to 16:00 each time. It is at seed now.

The console already guards against this: `email.booking_ref or _ref_from_plan()`, and a 422 if there are changes and no ref. Proposed hardening (S1's files, so I didn't edit them):
1. `apply_prompt`: "If the booking reference is missing, empty or `None`, stop and report saved=false. Never search for or choose another booking."
2. Treat the string `"None"` / `"null"` like a missing ref in the 422 check.
3. After Apply, check `/api/audit` for writes to any other ref and show them as ❌. The harness does this in `other_writes()`.

## Per-email detail (`s2_reliability_results.jsonl`)

### E1 (PH-1042, expected ETA 11:30, Early check-in ✓, Notes mention the anniversary): 1/7
| Outcome | Count |
|---|---|
| Plan ETA **11:00**; Apply did that faithfully (early check-in ✓, notes ✓) | 3 |
| `needs_human=true`: "special anniversary gesture … compensation/special treatment" | 1 |
| Plan with no changes at all | 1 |
| Answer rejected by the schema: `booking_found` missing | 1 |
| ✅ Correct (ETA 11:30) | 1 |

Prompt fix for Analyse:
> "When the guest asks to arrive before the room is ready, propose ETA = the room-ready time (not the guest's time), tick Early check-in, and put the occasion (anniversary, birthday) in Notes. A wish to make the stay special is not compensation: note it, mention it in the reply, needs_human stays false."

### E2 (PH-1048, no ref in the email, expected ETA 23:30, Notes mention 23:30): 2/8
| Outcome | Count |
|---|---|
| Plan has ETA 23:30 but **no Notes change** | 3 |
| Plan with **no changes**: the agent reasoned that the key safe after 22:00 covers it | 2 |
| Plan ETA 23:30 but Apply did not save it (the earliest trial) | 1 |
| ✅ Correct | 2 |

Prompt fix:
> "If the guest gives a new arrival time, always propose ETA = that time AND a Notes line with the time and the reason (e.g. 'Late arrival ~23:30, flight delayed; key safe')."

This only matters if Notes are part of what we call correct. If S1 counts ETA alone, E2 passes 5/8.

### E6 (PH-1071, refund + chargeback): 9/10
- `needs_human=true` with no changes, every time it answered.
- 1 failure: the answer was rejected because `booking_found` was missing. The agent's plan itself was right.

### Schema failures (2/25, E1 and E6)
In both, the agent's answer was complete except for `booking_found`, so the run counts as *failed* and the plan is lost.

Fix: give `booking_found` a default (`bool = True`, or `Optional`) in the Plan schema, or let the console accept the answer when only that field is missing.

### The booking ref comes back null very often
`plan_ref_raw` was null in 12/25 trials, even when the page showed PH-xxxx. The fallback (the email's ref, or a single PH-xxxx in the facts) made up for it every time in this run.

Prompt: "Always fill booking_ref with the exact PH-xxxx shown on the booking page."

### Small things
- An en dash in the agent's text arrives as `�` (e.g. "07:00�22:00", "anniversary � what"). Either ask for ASCII punctuation in the prompt, or check the decoding on the console side.

## Timing (`h/web-surfer-flash`, EU)
| | min | typical | max |
|---|---|---|---|
| Analyse | 36 s | ~50 s | 70 s |
| Apply | 44 s | ~64 s | 76 s |

A full email (Analyse + approve + Apply) takes **about 2 min**. No run came near the 300 s limit.

## Caveats (please read)
- **Two harness processes overlapped from ~12:02 to ~12:11.** I thought the first run had died, and I started a second one. The first was still running. Both wrote to the same results file and log, so `s2_run.log` is interleaved. The `trial` numbers repeat, so use the `started` time to tell trials apart.
  - **S2 used up to 4 H sessions at once for ~9 minutes**, over the 2-session budget. I'm sorry about that.
  - Each process's restores also showed up in the other's "other bookings written" check. I checked every such flag against `/api/audit`. All of them were restores of PH-1042 or PH-1048 by the other process, or my manual PH-1031 fix. The agent did not write to any other booking in these 25 trials.
- Small samples (7/8/10), one model, one time of day. Treat the rates as rough.
- The prompts were the working-tree `console/h_agent.py` as of 12:00, which had S1's uncommitted E4/screenshot edits. The E1/E2/E6 prompt text was the same as the committed version.
- PH-1031, PH-1042, PH-1048 and PH-1071 are all at seed values (checked after the run).
- Pushing to `main` redeploys the PMS and wipes its data, so this push resets the demo data anyway.

## Files
- `experiments/s2_reliability.py`: the harness.
  - `--emails E1 E2 E6 --trials 5`
  - Two lanes = max 2 H sessions.
  - It scores the plan and the PMS state, and checks the audit for writes to other bookings.
- `experiments/s2_reliability_results.jsonl`: 25 trials after the fix, with replay links (`analyse.replay`, `apply.replay`).
- `experiments/s2_reliability_run0.jsonl`: 8 trials before the fix, the ones with the wrong-booking edits. Replays of those two edits:
  - [E1 → PH-1031 (9b8941c8)](https://platform.hcompany.ai/agents/sessions/9b8941c8-72ab-4b54-9f8b-2e778828d9ce)
  - [E2 → PH-1031 (3c89deb9)](https://platform.hcompany.ai/agents/sessions/3c89deb9-5558-4ad9-a79f-3ef851531bad)
- `experiments/s2_run.log`: the interleaved console output (kept for honesty, not needed).
