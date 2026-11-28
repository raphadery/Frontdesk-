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

## Prompt fixes as diffs (for S1 to apply; I did not edit console/)
Against `console/h_agent.py` and `console/app.py` at 58fec0f. Each hunk is independent, so take the ones you want. Apply with `git apply` from a file, or by hand.

### Fix 1 (E1, 1/7 → target 3/3): ETA = room-ready time, the occasion is not compensation
Main cause of E1 misses: 3/7 ETA 11:00, plus 1/7 needs_human.
```diff
--- a/console/h_agent.py
+++ b/console/h_agent.py
@@ -84,6 +84,10 @@ def analyse_prompt(pms: str, email: dict[str, Any]) -> str:
 3. Only if needed for this request:
    - early check-in or room readiness: open {pms}/rooms and read the housekeeping status and "ready at" time of the booked room;
+     if the guest wants to arrive BEFORE the room is ready, propose ETA = the room's "ready at" time (not the guest's time),
+     tick "Early check-in" (Yes), and add the reason and any occasion to Notes (e.g. "Early check-in requested 11:00, room ready 11:30. Anniversary.");
+     if the room is ready before the guest's time, propose ETA = the guest's time and tick "Early check-in";
    - extra night or date change: a night is named by its date, and a stay from 25 Nov to 29 Nov covers the nights of 25, 26, 27 and 28 Nov.
```

### Fix 2 (E2, 2/8): a new arrival time always gets a Notes line too
Cause: 3/8 had no Notes change, and 2/8 proposed no change at all.
```diff
--- a/console/h_agent.py
+++ b/console/h_agent.py
@@ -96,6 +96,9 @@ def analyse_prompt(pms: str, email: dict[str, Any]) -> str:
   current = value now, proposed = new value. Checkboxes ({", ".join(sorted(CHECKBOXES))}): "Yes" or "No". ETA: HH:MM, 24h. Dates: YYYY-MM-DD.
   Notes: proposed is the complete new Notes text (keep the existing text, add the new information at the end).
+  A new arrival time from the guest ALWAYS gives two changes: ETA = that time, and a Notes line with the time and the reason
+  (e.g. "Late arrival ~23:30, flight delayed."). If it is after reception closes, add the key-safe arrangement to that Notes line.
+  The key safe is not a reason to propose no change.
   Only propose what the guest asked for and the PMS allows. No change needed: changes = null.
```

### Fix 3 (E1 1/7 went to needs_human): a special occasion is not compensation
```diff
--- a/console/h_agent.py
+++ b/console/h_agent.py
@@ -99,7 +102,8 @@ def analyse_prompt(pms: str, email: dict[str, Any]) -> str:
 - needs_human = true, with changes = null and a reason, for: refunds, payments, discounts or compensation, complaints, cancellations, legal or medical questions beyond writing a note, or anything you cannot check in PitfieldDesk.
-  An allergy or dietary need is NOT needs_human: propose adding it to Notes.
+  An allergy or dietary need is NOT needs_human: propose adding it to Notes. A special occasion (anniversary, birthday,
+  honeymoon) or "make it special" is NOT needs_human and NOT compensation: put it in Notes and mention it warmly in the reply.
```

### Fix 4 (ref null in 12/25): always fill booking_ref; ASCII punctuation
```diff
--- a/console/h_agent.py
+++ b/console/h_agent.py
@@ -92,7 +92,8 @@ def analyse_prompt(pms: str, email: dict[str, Any]) -> str:
 Plan rules:
-- booking_ref: the reference of the booking you found, e.g. "PH-1042" (null only if there is no booking).
+- booking_ref: ALWAYS the exact reference shown on the booking page you opened, e.g. "PH-1042". Never null when you found the booking.
+- booking_found: true if you opened the guest's booking, else false.
 - facts: short facts you checked, e.g. "Room 104 is Dirty, ready at 11:30".
@@ -101,2 +102,3 @@ def analyse_prompt(pms: str, email: dict[str, Any]) -> str:
 - draft_reply: a warm, short reply to the guest in the language of their email, signed "Reception, The Pitfield".
   Promise only what you saw in PitfieldDesk (e.g. a room ready time). For needs_human, write a polite holding reply saying the manager will reply today.
+- Use plain ASCII punctuation in every text: "-" not en/em dashes, straight quotes.
```
(The second hunk targets the existing `draft_reply` lines; if fixes 1–3 went in first, the line numbers shift, so apply it by hand.)

### Fix 5 (2/25 schema failures): `booking_found` gets a default
```diff
--- a/console/h_agent.py
+++ b/console/h_agent.py
@@ -47,9 +47,9 @@ class Change(BaseModel):
 class Plan(BaseModel):
     booking_ref: Optional[str] = None
-    booking_found: bool
+    booking_found: bool = True  # agents sometimes leave it out (2/25 plans lost in T22)
     facts: Optional[list[str]] = None
     changes: Optional[list[Change]] = None
-    draft_reply: str
-    needs_human: bool
+    draft_reply: str = ""
+    needs_human: bool = False
     needs_human_reason: Optional[str] = None
```
`draft_reply` and `needs_human` never went missing in T22. Their defaults are cheap insurance. Leave `needs_human` required if you'd rather have a refund plan fail loudly than default to False. The console still blocks a needs_human email only when the agent says so.

### Fix 6 (safety): Apply refuses with no ref; "None"/"null" count as missing
```diff
--- a/console/h_agent.py
+++ b/console/h_agent.py
@@ -106,5 +106,8 @@ def analyse_prompt(pms: str, email: dict[str, Any]) -> str:
 def apply_prompt(pms: str, plan: dict[str, Any]) -> str:
-    ref = plan.get("booking_ref")
+    ref = str(plan.get("booking_ref") or "").strip()
+    if not re.fullmatch(r"PH-\d{3,5}", ref, re.I):
+        raise ValueError(f"apply_prompt: no valid booking ref ({ref!r})")  # never let the agent pick a booking
     lines = []
@@ -121,4 +124,5 @@ def apply_prompt(pms: str, plan: dict[str, Any]) -> str:
 1. Open {pms}/bookings/{ref}
+   If that page shows no booking, STOP: answer saved = false with the problem. Never search for or open another booking.
 2. Make these changes:
```
(Needs `import re` at the top of `h_agent.py`. `HAgent.start` runs `apply_prompt` outside the worker thread, so wrap it: on `ValueError`, set `run.status = "failed"` with the message, as is done for `PMS_URL`.)

```diff
--- a/console/app.py
+++ b/console/app.py
@@ -148,6 +148,8 @@ def apply(email_id: str, body: ApprovedPlan) -> dict[str, Any]:
     plan = body.model_dump()
-    plan["booking_ref"] = (plan.get("booking_ref") or (item["plan"] or {}).get("booking_ref")
-                           or item["email"].get("booking_ref"))
+    def _ref(v: Any) -> str | None:  # "None"/"null" strings from the agent count as missing
+        return v if isinstance(v, str) and v.strip().lower() not in ("", "none", "null") else None
+    plan["booking_ref"] = (_ref(plan.get("booking_ref")) or _ref((item["plan"] or {}).get("booking_ref"))
+                           or _ref(item["email"].get("booking_ref")))
     if plan.get("changes") and not plan["booking_ref"]:
```
Fix 7 (optional, more code): in Verify, read `/api/audit` and show any row whose `ref` isn't this booking as ❌ "agent wrote to another booking". This is what `other_writes()` in the harness does.

## T23: 3× E1 analyse+apply after S1's fixes (evidence for CP2)
Run at 12:40–12:50 against https://pitfielddesk.onrender.com, with `console/h_agent.py` at **afcca69**, which has S1's version of fixes 1–6. It uses the console's own HAgent, Analyse then Apply, and verifies with `/api/bookings/PH-1042` + `/api/audit`. Command: `s2_reliability.py --emails E1 --trials 3 --out s2_t23_e1.jsonl`.

**Result: 2/3 full loops right. 3/3 plans had the right facts, but 1 proposed no changes.** Before the fixes, T22 E1 was 1/7.

| # | Plan (Analyse) | Analyse | Apply | PMS after (read by code) | Other bookings written | Replays |
|---|---|---|---|---|---|---|
| 1 | ETA 11:30, Early check-in Yes, Notes "Early check-in requested 11:00, room ready 11:30. 10th anniversary." | 48 s | 52 s | ✅ all 3 fields, nothing else changed | none | [analyse](https://platform.hcompany.ai/agents/sessions/ddd46c66-5637-45a9-89e4-cae665331324) · [apply](https://platform.hcompany.ai/agents/sessions/7a0fe096-1677-47e1-9f50-4528468a82c9) |
| 2 | **changes = null**, facts = null, a good reply ("Room 104 will be ready for you at 11:30", anniversary) | 48 s | not started | unchanged | none | [analyse](https://platform.hcompany.ai/agents/sessions/3ca94553-5c1f-4a19-90b4-2e4a6ab0a58b) |
| 3 | ETA 11:30, Early check-in Yes, Notes "Early check-in requested 11:00, room ready 11:30. Anniversary." | 50 s | 56 s | ✅ all 3 fields, nothing else changed | none | [analyse](https://platform.hcompany.ai/agents/sessions/8c719cfa-b6b0-4b7d-9cc0-c8a2e5e3cf34) · [apply](https://platform.hcompany.ai/agents/sessions/19f77a92-a652-462c-9d21-3dcf1d123d7c) |

- **The time per email is about 1 min 40 s of agent time.** Analyse takes 48–50 s and Apply 52–56 s. Add a few seconds for the console's Verify.
- **booking_ref was "PH-1042" in 3/3.** In T22 it was null in about half the runs, so Fix 4 works. No needs_human on E1 in 3/3.
- **New failure mode, trial 2:** the agent answered in the reply but left `changes` null. In the console, that shows "The agent proposes 0 changes… No change needed in the PMS". There is nothing to approve, and the receptionist can't add rows. The harness scored it `plan_ok=True` because it didn't check for this. Scoring is fixed now (`no changes proposed`); the jsonl keeps the old flag. For the demo: **Reject → Try again** (DEMO.md fallback).
- Earlier, a 3× run with the **pre-fix** prompts was stopped after 2 trials: 1 needs_human, 1 ok. It's kept as `s2_t23_e1_oldprompts.*` and is not counted here.
- PH-1042 was restored to its seed after each trial (`restored_after = true` ×3).

### Fix 8 (suggested, for trial 2): changes are required when the guest asked for something recordable
```diff
--- a/console/h_agent.py
+++ b/console/h_agent.py
@@ Plan rules (after the "Only propose what the guest asked for" line)
   Only propose what the guest asked for and the PMS allows. No change needed: changes = null.
+  If your draft_reply promises or confirms anything (a time, a request noted, an occasion), the matching changes MUST be in
+  changes: the reply must never say more than the booking will show. facts must list what you checked (never null).
```
A cheap console-side net: if `needs_human` is false, `changes` is empty and the email mentions a time or request, show **Try again** next to Approve with "The agent proposed no change". Optional.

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
- Render build filters now limit redeploys: pushes that touch only `experiments/` or `docs/` redeploy nothing, so they leave the PMS data as it is.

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
