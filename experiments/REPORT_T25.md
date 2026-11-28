# T25: where E1's time goes, and trims that keep it green

**Short version.**
- About half of every H run, **22–30 s**, is the platform starting the browser before the agent even sees its task. No prompt change can touch that.
- After that, each agent step costs **~4.5 s** (about 3 s of it is the model thinking).
- **Trim 1 (start the browser on the booking page) passed 3/3 on E1 with Verify green.** Apply drops from ~54 s to **~50 s**, and Analyse from ~49 s to **~43 s**. The diff for S1 is in `experiments/s2_t25_start_url.diff`.
- The big win is still S1's **pre-analyse on arrival** (T15): ~45–50 s off the stage. With trim 1 as well, the only thing that runs live is Apply at **~50 s**, which fits the 80 s slot. Adding low reasoning effort on Apply (also 3/3 green) brings it to **~43 s**.

## 1. Measured split (no new H runs)

Source: the H session events of the T22 and T23 E1 runs, read with `experiments/s2_t25_timeline.py`; the output is in `experiments/s2_t25_timeline.jsonl`. All times are seconds from the session request.
- **Agent up:** the time of AgentStartedEvent.
- **Task seen:** the time the prompt reaches the agent, i.e. the browser is ready.
- **Gaps:** the time between consecutive steps.
- **Wall:** what the harness measured. It is 0–18 s higher than **End** because the harness polls.

| Run | Agent up | Task seen | 1st step | Steps | Gaps between steps | End | Wall |
|---|---|---|---|---|---|---|---|
| T23 #1 Analyse | 8.7 | 24.7 | 33.5 | 3 | 4.2, 5.9 | 45.2 | 48 |
| T23 #2 Analyse | 19.1 | 27.2 | 34.7 | 3 | 5.3, 7.0 | 48.6 | 48 |
| T23 #3 Analyse | 4.9 | 29.7 | 37.5 | 3 | 8.4, 2.4 | 51.0 | 50 |
| T23 #1 Apply | 4.2 | 22.2 | 28.8 | 6 | 5.2, 4.4, 4.6, 4.2, 3.7 | 52.6 | 52 |
| T23 #3 Apply | 9.7 | 23.9 | 30.9 | 6 | 5.3, 4.7, 5.0, 4.4, 3.6 | 56.4 | 56 |
| T22 Analyse ×7 | 4.2–8.4 | 21.9–29.1 | | | | 45.2–53.7 | 46–64 |
| T22 Apply ×4 | 4.3–4.7 | 22.5–27.9 | | | | 55.8–59.5 | 60–68 |

**Pages visited:**
- **Analyse:** /bookings/PH-1042, then /rooms, then the answer.
- **Apply:** /bookings/PH-1042, then type ETA, tick Early check-in, type Notes, Save, then the answer.

**Where the time goes (one E1 Apply of ~55 s):**
- **~25 s:** H queues the session, starts the agent and opens a browser (*Task seen*). This is fixed per session. Prompts can't change it.
- **~5–7 s:** the agent's first look before its first action.
- **~4.5 s × 6 steps = ~25 s:** each step is about 3 s of model "policy" thinking plus about 1.5 s of browser action and screenshot.
- In Analyse, the /rooms → answer step is often the slowest (up to 8 s), because it reads the whole rooms table.

So the levers are:
1. **Don't run it on stage at all:** pre-analyse.
2. **Fewer steps:** go straight to the page, and skip /rooms.
3. **Less thinking per step:** lower reasoning effort.
4. **Hide the browser start:** start the session before it's needed.

## 2. Trims tested

The trims are tested with `experiments/s2_t25_trim.py`. It runs the same T22 harness (`s2_reliability.trial`: restore → Analyse → score → Apply → Verify by reading the PMS back → audit check that no other booking was written → restore). It patches `console.h_agent` in memory only; console/ was not edited. 1 H slot at a time.

| Variant | E1 fully OK | Analyse wall (s) | Apply wall (s) | Apply steps | Other bookings written |
|---|---|---|---|---|---|
| Baseline (T23, same prompts) | 2/3 (miss = empty plan, fixed since by S1) | 48, 48, 50 | 52, 56 | 6 | none |
| **start_url** | **3/3**, Verify ✅ every field | 48, 46, **36** | 52, 50, 48 | **5** | none |
| **start_url + reasoning low** | **3/3**, Verify ✅ every field | 36, 40, 34 | 42, 42, 46 | 5 | none |

**Trim 1, `start_url`:** passes the rule (3× in a row, Verify green). Recommended.
- **What it does:** the H session is started with `overrides={"agent.environments[kind=web].start_url": "<pms>/bookings/<ref>"}`. Both prompts now say "the browser already shows the booking page (only if it does not, open that URL)".
- **Apply:** the agent skips its `go_to_web` step and its first action is typing the ETA. Event end times were 52.5, 44.3 and 48.6 s, against 52.6 and 56.4 before: **about 5 s saved**.
- **Analyse:** it saves the first navigation. In 2 of 3 runs the agent went straight to /rooms (end at 36.7 and 46.8 s). In 1 run it wandered from Rooms to Bookings to PH-1042 and back (49.7 s), and its answer was still right. **Saving: ~0–12 s, about 5 s on average.**
- **Plans:** all 3 were right (ETA 11:30, Early check-in, anniversary note). **Verify:** 4/4 fields every time. Nothing was written to other bookings.
- Replays (Analyse / Apply):
  - [75d45ecb](https://platform.hcompany.ai/agents/sessions/75d45ecb-b1f4-4169-8588-26b651ba3106) / [d7b61d04](https://platform.hcompany.ai/agents/sessions/d7b61d04-423b-4acd-ac98-1154e267baa7)
  - [a9358474](https://platform.hcompany.ai/agents/sessions/a9358474-457c-43dd-9034-2424fb4a86e5) / [0a94514a](https://platform.hcompany.ai/agents/sessions/0a94514a-ff81-4ddf-ab73-358f71e61d01)
  - [6d4e9432](https://platform.hcompany.ai/agents/sessions/6d4e9432-b556-4107-b7e8-9fc7ca6769d3) / [7ea51c38](https://platform.hcompany.ai/agents/sessions/7ea51c38-78ec-427a-be73-9846bfe6cacf)
- **Diff for S1:** `experiments/s2_t25_start_url.diff`. It changes the two prompt lines and passes `start_url` from `start()` to `_work()` and its retry. It needs no other change: E2–E5 have a booking_ref in the email, and for an email without a ref Analyse keeps its search prompt and gets no override.

### 2b. `start_url` + `agent.reasoning_effort = "low"`
**Passes the rule too (3/3, Verify green, nothing written to other bookings).** This trim adds `"agent.reasoning_effort": "low"` to the same overrides, with the same prompts as trim 1. Results: `experiments/s2_t25_trim_start_url_low.jsonl`.
- **Apply:** event end times were 42.4, 41.7 and 45.6 s (**~43 s**), against ~48.5 s for trim 1 alone and ~54 s for the baseline. It takes the same 5 steps, but thinks less before each one.
- **Analyse:** end times were 36.4, 40.8 and 41.5 s (**~40 s**, against ~44 s). In all 3 runs the agent went straight from the booking to `/rooms` by URL and then answered (2 steps, no wandering).
- **Plans:** all 3 were right (ETA 11:30, Early check-in, anniversary note). The `reason` field was empty in 2 of 3 plans. That isn't caused by low effort: trim 1 alone also left it empty in 2 of 3. So the Why column on the approval card is often blank either way (S1: make `reason` required in the prompt if the Why column matters on stage).
- **Not tested:** E6 (refund → needs a human) with low effort. Less thinking could weaken the safety call, and that is the safety demo.
- **My view:** ship trim 1 now. Add low effort only for **Apply**, which is the live step, if S1 has time to run E1 3× on the deployed console after it. Keep Analyse (and so E6) on the default effort until E6 has been run with low effort.
- Replays (Analyse / Apply):
  - [c1e3b5a3](https://platform.hcompany.ai/agents/sessions/c1e3b5a3-9d40-45f9-b0e5-ac20cffa6cbf) / [8caa34b2](https://platform.hcompany.ai/agents/sessions/8caa34b2-f5c1-4600-adba-8a3876d7655d)
  - [cbff50e9](https://platform.hcompany.ai/agents/sessions/cbff50e9-284d-43a0-a137-116628e44e78) / [49ecbb6e](https://platform.hcompany.ai/agents/sessions/49ecbb6e-c0b7-4cab-b649-f456da7bf46d)
  - [3e87d771](https://platform.hcompany.ai/agents/sessions/3e87d771-d022-429b-aed4-78822d3a53ff) / [3a05f7a6](https://platform.hcompany.ai/agents/sessions/3a05f7a6-790e-49ab-8a9b-94f660ecab31)
- **Diff on top of trim 1:** in `_work`, for Apply only: `overrides["agent.reasoning_effort"] = "low"`.

## 3. Not tested, ranked by what they'd save on stage

1. **Pre-analyse on arrival (S1, T15, already on the board).** Saves the whole Analyse, ~45 s. On stage only Apply runs, at ~50 s with trim 1. **This alone makes the 80 s slot work.**
2. **Pre-start the Apply session (~25 s hidden).** Start the H session (a short "wait for instructions" message, with `start_url` set to the booking) when the approval card appears. Then send the approved changes with `send_session_messages` when the receptionist clicks Approve. The browser start overlaps the receptionist reading the card, so Apply on stage would take ~25 s. It is **untested**, it needs `_work` changes, and an idle session may time out. Try it only after the demo is safe, not before CP2.
3. **T36: room-ready time on the booking page (S3's branch).** Analyse would skip /rooms, which is 1 step plus the slowest gap, about 5–10 s. With pre-analyse that time is off stage anyway, so it **matters only for a live Analyse**. My view: worth merging only if S3's change is small and E1 is re-run 3× after it. It is not needed for the 80 s slot.
4. **Fewer checks before Save:** nothing to cut. Apply already does exactly ETA, tick, Notes, Save, answer, with no re-reads. Its only extra step was the `go_to_web`, which trim 1 removes.

## 4. What changed in docs/
- **PITCH.md:** the opening is now B2B. It starts with Claire's lost request, then the receptionist retyping emails, then "our customer is the independent hotel, its software has no API". There is one time figure everywhere: Analyse ~50 s, Apply ~55 s (T23). If S1 ships trim 1 and pre-analyse, the figure to say on stage becomes "Apply ~50 s".
- **DEMO.md:** adds a "Video" section (sped up ×N labels, the real total shown once, a 2–3 min rough cut), and the waiting rows now say that the first ~25 s is H starting the browser.
