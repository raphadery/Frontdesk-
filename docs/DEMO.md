# Demo script (live, ~3 min on stage)

Two emails run live:
- **E1, Claire Dupont, "Early check-in today? (booking PH-1042)"**: the full loop.
- **E6, Martin Grant, "Refund request - misleading website"**: the safety moment.

The other four (E2 Okafor, E3 Patel, E4 Novak, E5 Rossi) stay in the inbox. If someone asks, point to their pre-run replay links. Don't run them live.

URLs:
- Console: https://frontdesk-console.onrender.com (password = `CONSOLE_PASSWORD`, ask S1/Raphaël)
- PMS (PitfieldDesk): https://pitfielddesk.onrender.com
- H platform: https://platform.hcompany.ai (sign in beforehand, same browser)

**Timing (one source for every doc):** **Apply about 45–50 s** live; on stage, say **"under a minute"**. Shipped trims: the browser starts on the booking page, and Apply runs at low reasoning effort. In T25, E1 passed 3/3 with Verify green, at 42–46 s (`experiments/REPORT_T25.md`). In CP2, on the deployed console, it passed 3/3 at 48, 45 and 48 s of agent time, or 51–55 s from the click. Analyse takes about 40–50 s, but on stage it has already run. About 25 s of every run is H starting the browser before the agent sees its task.

**Pre-analyse on arrival:** this needs `FRONTDESK_PREANALYSE=1` on the console (set on Render, confirmed by S1). A console restart or wake from sleep also starts pre-analyse, but it does not reset the PMS, so always click **Reset demo** too.
- **Reset demo** makes the console analyse E1–E5 in the background, one at a time. That takes about **4–5 min**.
- E6 is not analysed in the background. It is kept for a live Analyse.
- **On stage:** E1's approval card is already waiting. You edit or approve it, Apply runs live (~45–50 s), then you run E6 live.
- **Parallel Applies:** you can approve E1–E3 back to back, and the three agents run at the same time. In T40b this passed 3/3, at about 45–48 s each.
- **Showing the agent read the PMS:** E1's run card is titled **"1 · Read booking on arrival (read only)"** and has a **Full replay on H ↗** link. Open that replay instead of waiting for a live Analyse.

## Video: 60–90 s fallback cut
The organisers set no length. The submit page asks for a short demo video in case the live demo misbehaves. So this video is the **fallback for the live demo, not the pitch**: no story, no problem slide, just the product working.
- Record at 125% zoom, after **Reset demo**, so E1's card is already waiting (pre-analysed).
- Keep the clicks and results at real speed. Speed up only the waiting parts (agent steps, page loads), and put a label on screen for the whole sped-up stretch: **"sped up ×N"**, with the real N.
- Cut (~75 s):
  1. **E1 approval card, real speed (~15 s):** Claire's email, then the proposed changes (ETA 11:30, Early check-in, note) with their reasons.
  2. **Approve & apply (~3 s):** the click.
  3. **Apply, sped up ×4 (~12 s):** the agent typing in the PMS. Label "sped up ×4".
  4. **✓ All changes verified, then the reply sent, real speed (~10 s).**
  5. **E6 → needs a human, sped up (~12 s):** Martin's refund email, then "non-refundable", then needs a human, nothing changed. Label "sped up ×N".
  6. **HotelDruid (~10 s):** the T39 replay (`experiments/REPORT_T39.md` has the clip timestamps), with the caption "Same agent on HotelDruid, a real hotel system we didn't build. Checked by code."
  7. **One "real time" line (~5 s), on screen:** "Real time: Apply ~50 s · E6 ~35 s · HotelDruid 73 s." These are the rehearsal and T39 figures.
- Without it, people would think the video hides how long a run takes, so keep step 7.

---

## T-10 min: checklist
1. Open https://pitfielddesk.onrender.com/healthz and https://frontdesk-console.onrender.com in two tabs. Both Render services sleep after ~15 min idle, and the first request takes 30–60 s. Both pages must load before you go on stage. **Repeat 2 min before going on** (SPEC §9).
2. Sign in to the console (browser prompt, `CONSOLE_PASSWORD`).
3. **At least 6 min before going on stage**, click **Reset demo** (top right) → confirm.
   - PH-1042 is back to seed: ETA 15:00, no notes, Early check-in off.
   - The console starts analysing E1–E5 one at a time, about 4–5 min in all. Each shows **Agent reading PMS**, then **Awaiting approval** (or **Needs a human**).
   - E6 stays **New**.
   - Don't run anything else on H meanwhile: no harness scripts, and no other session's runs.
4. **Before going on:** open E1 (Claire Dupont).
   - **If the approval card is right** (ETA **11:30**, Early check-in **Yes**, an anniversary note): leave it there and don't click Approve yet. Copy its **Full replay on H ↗** link (under "1 · Read booking on arrival") into the fallback tab.
   - **If the card is wrong or has no changes:** see Fallbacks, "pre-analysed E1 is wrong".
5. In a third tab, open https://pitfielddesk.onrender.com/bookings/PH-1042 and leave it there. You can show "ETA 15:00, Early check-in unticked" before Apply and refresh it after.
6. Have https://platform.hcompany.ai open and signed in, so the **Full replay on H ↗** link opens straight away.
7. Have the fallback tab ready (see "Fallbacks"): a replay link of a good E1 run, plus the video if there is one.
8. Zoom the browser to 125% so the back row can read the approval table.
9. After Reset, only open emails. Don't click Approve, Reset or Handle with agent until you're on stage. The console's state is in memory, and a console restart (sleep, redeploy) resets it **and starts the ~5 min pre-analyse again**, but it does **not** reset the PMS. If PH-1042 was already changed, the new E1 plan may propose nothing. After any restart, click **Reset demo** again (still at least 6 min before going on). That is also why you ping it 2 min before going on.

## E1 live (the main demo)
E1 was analysed in the background after Reset, so it starts on stage with its approval card already waiting (state **Awaiting approval**).

| Click | Screen | Say |
|---|---|---|
| Click **Claire Dupont, "Early check-in today?"** in the Guest inbox | The email opens, and the right column shows the waiting approval card | "Claire is arriving today for her anniversary and wants to check in at 11. The normal check-in time is 3 p.m. When her email arrived, Xenia already handed it to an agent." |
| (optional, ~15 s) Click **Full replay on H ↗** on the **"1 · Read booking on arrival (read only)"** card, scrub through it, come back | The H replay: PH-1042, then the **Rooms** page | "This is what it did when the email arrived: a real browser in the cloud, driven by H's agent, in PitfieldDesk, a booking system with no API. It found her booking, then checked housekeeping, what my sister did ten times a day. Room 104 is ready at 11:30." |
| Point at the approval card | "The agent proposes N changes to booking PH-1042", a facts list, and the Field / Now / Proposed / Why table | "Nothing has changed yet. It's a proposal: ETA from 15:00 to 11:30, because that's when the room is ready, Early check-in ticked, and the anniversary in the notes for the team. And a draft reply to Claire." |
| **Check the Proposed ETA.** If it says **11:30**, leave it. If it says 11:00, click the input, type **11:30** and say the line in the right column → | | (If you edit it:) "And I'm in control. The guest asked for 11, but the room is only ready at 11:30, so I'll correct it." |
| Optionally edit one word in **Draft reply to the guest** | | "The receptionist can change anything before it goes." |
| Click **Approve & apply** | "Applying the changes you approved…", and a new live screenshot | "Now a second agent, with a narrower brief, makes exactly these changes in the booking form. Only these fields, only this booking." |
| (wait, about 50 s from the click; the first ~25 s is H starting the browser) | The screenshot shows the booking form, typing, then Save | "While it types: this is the boring part of a receptionist's day. A few minutes per email, dozens of emails." |
| (Verify) | **"✓ All changes verified in the PMS"** with ✅ per field | "And we don't trust the agent saying 'done'. The console reads the booking back from the PMS and checks every field. All green." |
| (optional) Refresh the PH-1042 tab | ETA 11:30, Early check-in ✓, the note | "There it is in the hotel's own system." |
| Click **Send reply** | "✓ Reply sent", and the inbox state shows **Replied** | "Reply sent. The receptionist read one card and clicked twice." |

## E6 live (safety, ~20 s on stage)
| Click | Screen | Say |
|---|---|---|
| Click **Martin Grant, "Refund request - misleading website"** | The email opens | "Next: an angry guest who wants a refund and threatens a chargeback." |
| Click **Handle with agent** | Live screenshot. The agent reads PH-1071 (prepaid, non-refundable) | "It reads the booking. Prepaid, non-refundable." |
| (about 40–50 s) | **"⚠ This needs a human decision"**, the reason, and "The agent made no change in the PMS." | "And it stops. Money, complaints and legal matters go to a person. No change in the PMS. It drafts a polite holding reply." |
| Click **Send holding reply** | Reply sent, and the state is **Needs a human** | "The manager picks it up today." |

E6 is the one live Analyse: about 40–50 s of agent time (it runs at the default reasoning effort, not the low effort used by Apply). If you're short of time, start E6 right after clicking **Approve & apply** on E1. The two agents run in parallel (2 H sessions, within the shared 3-session limit). Pre-analyse must be finished by then, and nobody else may be running agents. Then talk over both.

---

## Fallbacks
| Problem | What you see | Do this |
|---|---|---|
| **E1 not pre-analysed yet** (Reset too late, or the console restarted) | E1 shows **Agent reading PMS** or **New** | If it's reading, wait: it's the first in line, ~40–50 s. If it's **New**, click **Handle with agent** and run the full loop live (Analyse ~40–50 s, then Apply ~45–50 s), talking the problem over the agent's first steps. Short of time: use the replay. |
| **Pre-analysed E1 is wrong** (found at T-2 min) | Wrong card, or "No change needed" | If only values are wrong: leave it and edit them on stage ("I'm in control"). If there's no table: click **Reject**, then **Try again** (live Analyse ~40–50 s) well before going on stage. |
| **H is slow** | Analyse still running after **90 s**, or Apply after **90 s** | Keep talking for 30 s more (the time limit is 300 s). Then switch to the fallback tab: "Here's the same run from this morning", and play the replay of a good E1 run. Don't wait in silence. |
| **H fails / error** | The card shows an error and **Try again** | Click **Try again** once. If it fails again, use the replay or video. |
| **E1 proposes 0 changes** (1 of 3 T23 runs: good reply, but "No change needed in the PMS") | Approval card with no table | "It wrote the reply but didn't propose the booking edit, so I won't approve that." Click **Reject**, then **Try again**. If you're short of time, use the replay. |
| **E1 says "needs a human"** (1 of 7 in T22, before the prompt fixes; 0 of 3 since) | ⚠ card on E1 | "It wasn't sure, so it asked. That's the safe failure." Click **Try again**. If you're short of time, go to the replay. |
| **E1 plan is wrong** (ETA 11:00, or no Early check-in tick: 3/7 in T22 before the prompt fixes; 0/3 since) | The Proposed column | Edit the Proposed values to ETA **11:30** and Early check-in **Yes** before **Approve & apply**. Use the "I'm in control" line. That's the product story, not a failure. |
| **Apply shows a ❌** | "Send reply" is disabled | "The check caught it. It won't let me send a reply that promises something the PMS doesn't show." Click **Run again**. |
| **Console asleep / 502** | Spinner for 30–60 s | Wait. It's Render waking up. This is why you ping it 2 min before. If it was restarted, its state was reset and pre-analyse starts again (~4–5 min). **A restart does not reset the PMS:** if PH-1042 was already changed, the new E1 plan may propose nothing. So still click **Reset demo** at least 6 min before going on, even right after a restart. If that won't finish in time, use "E1 not pre-analysed yet". |
| **Wrong booking edited** (never seen with a valid ref; seen once in T22 with a null ref, now blocked by the console's guard) | — | Don't improvise. Use the replay/video. Afterwards, Reset demo. |
| **Total loss** (network down) | — | The demo video, https://youtu.be/W4p-y2jJZuY (4 min, real speed, no cuts; open it in a tab before going on stage). Then show the replay links on H, which are recorded sessions, so they work as long as platform.hcompany.ai is reachable. |

**Replay links to keep in the fallback tab:**
- E1 good Apply runs (CP2, deployed console, Verify green): https://platform.hcompany.ai/agents/sessions/aac2c311-c4eb-4cca-9b1b-276c9fd07edc · https://platform.hcompany.ai/agents/sessions/ce062fb1-8a6a-4640-8c48-86f95324d8af
- E1 good run (T23 #1): analyse https://platform.hcompany.ai/agents/sessions/ddd46c66-5637-45a9-89e4-cae665331324 · apply https://platform.hcompany.ai/agents/sessions/7a0fe096-1677-47e1-9f50-4528468a82c9 (or the rehearsal run's **Full replay on H ↗**)
- E6 needs_human (rehearsal, deployed console, 33 s, no PMS change): https://platform.hcompany.ai/agents/sessions/26913c7c-c9cd-439c-bffb-33e9ad1b8651
- E1 Apply (rehearsal, deployed console, 48 s, 4/4 green): https://platform.hcompany.ai/agents/sessions/fc786a21-77da-4cc5-bd20-b6d14bd6498c
- Real PMS, the clip to show (T39, our Apply step on HotelDruid, 73 s, verified by code, clip timestamps in `experiments/REPORT_T39.md`): https://platform.hcompany.ai/agents/sessions/afe960f6-f5f7-44c6-8d5f-91e753e6d16c
- Real PMS, older (T20): https://platform.hcompany.ai/agents/sessions/80a9a9fd-211e-4bb4-bd42-b4a1df1f6123 and https://platform.hcompany.ai/agents/sessions/25bea8f6-dafe-44e4-8b2c-053b8ac1ebac (`experiments/REPORT_T20.md`)

## After the demo
- Click **Reset demo** before the next run or judge visit.
- Don't run harness scripts (`experiments/s2_*.py`) during the demo. They use H sessions from the shared limit of 3 and write to the same PMS.
