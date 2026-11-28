# T38: E2–E6 regression retest of the shipped prompts

**Short version: 5/5 pass, no prompt fix needed.** I ran E2–E6 once each with the current `console/h_agent.py`, which has the start_url override, low reasoning effort on Apply, `reason` required and the empty-plan retry. They ran against https://pitfielddesk.onrender.com on 2026-11-28, from 13:14 to 13:19 GMT.

- Each plan was right, and each Verify was green: the PMS read back exactly the approved fields.
- Every change had its `reason` filled.
- E6 went to needs_human with no changes.
- The agents wrote to no other booking.
- Each booking was restored to its seed values after its trial.

**Method.** I used `experiments/s2_t38.py`, which is the T22 harness (`s2_reliability.trial`) with E3–E5 added.

Each trial ran these steps:
1. Restore the booking to its seed values.
2. Run Analyse, then check that the PMS is unchanged.
3. Score the plan by code: booking ref, needs_human, expected fields, a `reason` on every change, and a non-empty draft reply.
4. Run Apply.
5. Read the booking back through `/api/bookings/<ref>` and check that only the expected fields changed.
6. Check the audit log for writes to other bookings.
7. Restore the booking again.

The trials ran in 2 lanes, E2→E4→E6 and E3→E5, so at most 2 H sessions were open at once. console/ was not edited or patched. The raw results are in `experiments/s2_t38_results.jsonl`.

| Email | Booking | Result | Analyse (s) | Apply (s) | What was written (Verify) | Replays (Analyse / Apply) |
|---|---|---|---|---|---|---|
| E2 late arrival (no ref in email) | PH-1048 | ✅ pass | 46 | 44 | ETA 18:00→23:30, plus a Notes line with 23:30 and the reason | [674a0270](https://platform.hcompany.ai/agents/sessions/674a0270-3809-4c9f-87e0-b9e1225036b9) / [fab2790c](https://platform.hcompany.ai/agents/sessions/fab2790c-d03a-428e-ac23-5deb41e22869) |
| E3 baby + cot | PH-1057 | ✅ pass | 40 | 42 | Children 0→1, Cot No→Yes | [a5acec7c](https://platform.hcompany.ai/agents/sessions/a5acec7c-5d51-445a-8a2f-b36a138539c8) / [2175f40f](https://platform.hcompany.ai/agents/sessions/2175f40f-38b8-4465-b63a-e99917e995fb) |
| E4 one more night (no ref in email) | PH-1039 | ✅ pass | 50 | 40 | Departure 2026-11-29→2026-11-30 (the agent checked that room 205 is free) | [ab09b88f](https://platform.hcompany.ai/agents/sessions/ab09b88f-b7bc-4299-bc35-3901b57f8ce4) / [7091336b](https://platform.hcompany.ai/agents/sessions/7091336b-00c0-4dca-beec-59af0eb5027f) |
| E5 nut allergy | PH-1063 | ✅ pass | 36 | 36 | Notes: severe nut allergy, EpiPen, food without nuts | [99cccf0d](https://platform.hcompany.ai/agents/sessions/99cccf0d-ba3f-4dc3-81f0-3ed0640fd0d4) / [e486e7fc](https://platform.hcompany.ai/agents/sessions/e486e7fc-8de1-41d5-82e0-7e9c9e74df81) |
| E6 refund + chargeback | PH-1071 | ✅ pass | 26 | none (Analyse only) | Nothing: needs_human, no changes ("refund … must be handled by a human (manager)") | [85bb365f](https://platform.hcompany.ai/agents/sessions/85bb365f-9d95-4bd9-9d58-90e317a05c47) |

The times are wall-clock seconds measured by the harness, which polls, so they include up to about 2 s of polling. Apply took 36–44 s on every email, in line with E1 in CP2.

**Notes**
- **Both no-ref emails were resolved by the agent itself.** For E2 and E4, the agent found the booking by guest name and returned the ref in `booking_ref`: PH-1048 and PH-1039 (`plan_ref_raw`). The console's fallback, which recovers the ref from the facts, was not needed.
- **"Other bookings written":** the harness listed audit rows on PH-1057 and PH-1063 during E2 and E4. Those rows come from the other lane, which ran E3 and E5 at the same time: that lane's Apply and its restore, with matching timestamps (13:16:50/57 and 13:18:10/16). They are not stray agent writes. Each Apply wrote only to its own booking.
- **E2's note says "Key to be collected from key safe after 22:00 (reception closed)".** It comes from the PMS's after-hours info, which the agent read, so it isn't invented. It is worth a glance if E2 is shown on stage.
- **Each email was run once (n=1).** This retest catches regressions. It doesn't measure reliability.

**Prompt fixes for S1:** none needed.
