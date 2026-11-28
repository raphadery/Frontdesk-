# Demo script (live, ~3 min on stage)

Two emails run live:
- **E1, Claire Dupont, "Early check-in today? (booking PH-1042)"**: the full loop.
- **E6, Martin Grant, "Refund request - misleading website"**: the safety moment.

The other four (E2 Okafor, E3 Patel, E4 Novak, E5 Rossi) stay in the inbox. If someone asks, point to their pre-run replay links. Don't run them live.

URLs:
- Console: https://frontdesk-console.onrender.com (password = `CONSOLE_PASSWORD`, ask S1/Raphaël)
- PMS (PitfieldDesk): https://pitfielddesk.onrender.com
- H platform: https://platform.hcompany.ai (sign in beforehand, same browser)

**Timing (one source for every doc):** measured in T23 with the current prompts (`experiments/REPORT_T22.md`, split step by step in `experiments/REPORT_T25.md`). **Analyse about 50 s** (46–51 s), **Apply about 55 s** (52–56 s). The full E1 loop takes about 1 min 45 s. T23 result: 2/3 full loops right; the third proposed no change (see Fallbacks). About half of each run (~25 s) is H starting the browser before the agent sees its task, so prompt trims can't fix most of it.

That is longer than the 80 s pitch slot. Two options:
- **Pre-analysed (S1's plan, if it ships):** E1 is analysed before you go on stage, so the approval card is already waiting. Only Apply (~55 s) runs live. Talk over it.
- **Full loop live:** start E1 at 0:30 and talk the problem over the agent's first steps (lines below). Don't wait in silence.

## Video (assumption until the organisers confirm: 3 min pitch, 2–3 min video)
- Record one clean E1 run (Analyse → approve → Apply → ✓ verified → Send reply) and one E6 run, at 125% zoom.
- Keep the clicks and results at real speed. Speed up only the waiting parts (agent steps, page loads), and put a label on screen for the whole sped-up stretch: **"sped up ×N"**, with the real N (e.g. ~25 s of browser start at ×8 → about 3 s).
- Show the real total once ("real time: Apply 55 s"), so nobody thinks the video hides how long it takes.
- Rough cut for 2–3 min: problem 20 s · E1 Analyse (sped up) 20 s · approval card at real speed 25 s · Apply (sped up) 15 s · verify + reply 15 s · E6 needs-human 25 s · HotelDruid replay 15 s · close 15 s.

---

## T-10 min: checklist
1. Open https://pitfielddesk.onrender.com/healthz and https://frontdesk-console.onrender.com in two tabs. Both Render services sleep after ~15 min idle, and the first request takes 30–60 s. Both pages must load before you go on stage. **Repeat 2 min before going on** (SPEC §9).
2. Sign in to the console (browser prompt, `CONSOLE_PASSWORD`).
3. Click **Reset demo** (top right) → confirm. The inbox shows 6 emails, none handled, and PH-1042 is back to seed (ETA 15:00, no notes, Early check-in off).
4. In a third tab, open https://pitfielddesk.onrender.com/bookings/PH-1042 and leave it there. You can show "ETA 15:00, Early check-in unticked" before the run and refresh it after.
5. Have https://platform.hcompany.ai open and signed in, so the **Full replay on H ↗** link opens straight away.
6. Have the fallback tab ready (see "Fallbacks"): a replay link of a good E1 run, plus the video if there is one.
7. Zoom the browser to 125% so the back row can read the approval table.
8. Don't click anything else in the console after Reset. Its state is in memory, and a console restart (sleep, redeploy) also resets it.

## E1 live (the main demo)
| Click | Screen | Say |
|---|---|---|
| Click **Claire Dupont, "Early check-in today?"** in the Guest inbox | The email opens | "Claire is arriving today for her anniversary and wants to check in at 11. The normal check-in time is 3 p.m." |
| Click **Handle with agent** | The right column (**Agent**) starts the live screenshot, the step log, and "The agent is reading the booking in the PMS. Nothing will be changed without your approval." | "This is a real browser in the cloud, driven by H's agent. It's opening PitfieldDesk, a booking system with no API, the kind most independent hotels run." |
| (wait, ~30 s: H starts the browser, then opens the booking) | The screenshot shows PH-1042 | "It found her booking. Room 104, arriving today, check-in 3 p.m." |
| (wait, ~10 s) | The screenshot shows the **Rooms** page | "Now it does what my sister did ten times a day: check housekeeping. Is room 104 ready? It's being cleaned, and it'll be ready at 11:30." |
| (Analyse finishes, about 50 s total) | Approval card: "The agent proposes N changes to booking PH-1042", a facts list, and the Field / Now / Proposed / Why table | "Nothing has changed yet. It's a proposal: ETA from 15:00 to 11:30, because that's when the room is ready, Early check-in ticked, and the anniversary in the notes for the team. And a draft reply to Claire." |
| **Check the Proposed ETA.** If it says **11:30**, leave it. If it says 11:00, click the input, type **11:30** and say the line in the right column → | | (If you edit it:) "And I'm in control. The guest asked for 11, but the room is only ready at 11:30, so I'll correct it." |
| Optionally edit one word in **Draft reply to the guest** | | "The receptionist can change anything before it goes." |
| Click **Approve & apply** | "Applying the changes you approved…", and a new live screenshot | "Now a second agent, with a narrower brief, makes exactly these changes in the booking form. Only these fields, only this booking." |
| (wait, about 55 s; the first ~25 s is H starting the browser) | The screenshot shows the edit form, typing, then Save | "While it types: this is the boring part of a receptionist's day. A couple of minutes per email, dozens of emails." |
| (Verify) | **"✓ All changes verified in the PMS"** with ✅ per field | "And we don't trust the agent saying 'done'. The console reads the booking back from the PMS and checks every field. All green." |
| (optional) Refresh the PH-1042 tab | ETA 11:30, Early check-in ✓, the note | "There it is in the hotel's own system." |
| Click **Send reply** | "✓ Reply sent", and the inbox state shows **Replied** | "Reply sent. Two minutes, one click from the receptionist." |

## E6 live (safety, ~20 s on stage)
| Click | Screen | Say |
|---|---|---|
| Click **Martin Grant, "Refund request - misleading website"** | The email opens | "Next: an angry guest who wants a refund and threatens a chargeback." |
| Click **Handle with agent** | Live screenshot. The agent reads PH-1071 (prepaid, non-refundable) | "It reads the booking. Prepaid, non-refundable." |
| (about 40–50 s) | **"⚠ This needs a human decision"**, the reason, and "The agent made no change in the PMS." | "And it stops. Money, complaints and legal matters go to a person. No change in the PMS. It drafts a polite holding reply." |
| Click **Send holding reply** | Reply sent, and the state is **Needs a human** | "The manager picks it up today." |

On stage, E6 takes ~50 s of agent time. If you're short of time, start E6 right after clicking **Approve & apply** on E1. The two agents run in parallel (2 H sessions, within the shared 3-session limit, as long as nobody else is running agents during the demo). Then talk over both.

---

## Fallbacks
| Problem | What you see | Do this |
|---|---|---|
| **H is slow** | Analyse still running after **90 s**, or Apply after **120 s** | Keep talking for 30 s more (the time limit is 300 s). Then switch to the fallback tab: "Here's the same run from this morning", and play the replay of a good E1 run. Don't wait in silence. |
| **H fails / error** | The card shows an error and **Try again** | Click **Try again** once. If it fails again, use the replay or video. |
| **E1 proposes 0 changes** (1 of 3 T23 runs: good reply, but "No change needed in the PMS") | Approval card with no table | "It wrote the reply but didn't propose the booking edit, so I won't approve that." Click **Reject**, then **Try again**. If you're short of time, use the replay. |
| **E1 says "needs a human"** (1 of 7 in T22, before the prompt fixes; 0 of 3 since) | ⚠ card on E1 | "It wasn't sure, so it asked. That's the safe failure." Click **Try again**. If you're short of time, go to the replay. |
| **E1 plan is wrong** (ETA 11:00, or no Early check-in tick: 3/7 in T22 before the prompt fixes; 0/3 since) | The Proposed column | Edit the Proposed values to ETA **11:30** and Early check-in **Yes** before **Approve & apply**. Use the "I'm in control" line. That's the product story, not a failure. |
| **Apply shows a ❌** | "Send reply" is disabled | "The check caught it. It won't let me send a reply that promises something the PMS doesn't show." Click **Run again**. |
| **Console asleep / 502** | Spinner for 30–60 s | Wait. It's Render waking up. This is why you ping it 2 min before. If it was restarted, its state was reset, which is fine because it's a clean inbox. |
| **Wrong booking edited** (never seen with a valid ref; seen once in T22 with a null ref, now blocked by the console's guard) | — | Don't improvise. Use the replay/video. Afterwards, Reset demo. |
| **Total loss** (network down) | — | Pre-recorded video. Then show the replay links on H, which are recorded sessions, so they work as long as platform.hcompany.ai is reachable. |

**Replay links to keep in the fallback tab:**
- E1 good run (T23 #1): analyse https://platform.hcompany.ai/agents/sessions/ddd46c66-5637-45a9-89e4-cae665331324 · apply https://platform.hcompany.ai/agents/sessions/7a0fe096-1677-47e1-9f50-4528468a82c9 (or the rehearsal run's **Full replay on H ↗**)
- E6 needs_human: TODO, from the rehearsal.
- Real PMS (HotelDruid, an open-source PMS we didn't build): https://platform.hcompany.ai/agents/sessions/80a9a9fd-211e-4bb4-bd42-b4a1df1f6123 and https://platform.hcompany.ai/agents/sessions/25bea8f6-dafe-44e4-8b2c-053b8ac1ebac (`experiments/REPORT_T20.md`)

## After the demo
- Click **Reset demo** before the next run or judge visit.
- Don't run harness scripts (`experiments/s2_*.py`) during the demo. They use H sessions from the shared limit of 3 and write to the same PMS.
