# Pitch: 3 minutes (SPEC §10)

The script follows the timings in SPEC §10. The live demo clicks are in `docs/DEMO.md`. Words in *italics* are stage directions.

`TODO(sister)` marks numbers that wait for her answers (SPEC §11). Until then, say the hedged version given next to it. Don't invent a figure.

---

### 0:00 Story (30 s)
> Claire emails a small hotel: "It's our anniversary, can we check in early?" Nobody replies until evening. She arrives at 11, and nobody at the desk knows she asked.
> Her request didn't get lost because people don't care. It got lost because someone has to retype every email into the booking software by hand.
> My sister did that job, at the front desk of independent hotels in Évian. Every day: "Can we check in early?", "Our flight's late", "Can we add a cot?". Open the software, find the booking, check housekeeping, change two fields, write back.
> `TODO(sister)`: "She told me it was N emails a day and about M minutes each." *Until she answers, say:* "Dozens a day, a few minutes each."

### 0:30 Problem (20 s)
> Our customer is the independent hotel. Its booking software has no API, or one only big chains can pay for, so every integration tool skips it.
> The hotels my sister worked in ran OPERA Cloud, one of the most common hotel PMSs. It's a web app, which is exactly what our agent drives: no integration project, it uses the screen the receptionist already uses.
> The result: slow replies and forgotten requests for guests, and a receptionist retyping emails instead of looking after the guest in front of them. The only interface is the screen the receptionist uses.

### 0:50 Live demo (80 s)
*Click Claire Dupont. Her approval card is already waiting: the console analysed her email when it arrived (pre-analyse, see DEMO.md).*
> This is Frontdesk. Our demo booking system stands in for that screen. Claire wants to check in at 11 for her anniversary. When her email arrived, an H agent already handled the reading.
*(Optional, ~15 s: open "Full replay on H ↗" on the "1 · Read booking on arrival" card.)*
> It opened the hotel's booking system in a real browser, with no API, found her booking, and checked housekeeping: room 104 is ready at 11:30.
*Point at the approval card.*
> It proposes exact changes: ETA 11:30, early check-in, a note for the team. And a reply. Nothing has changed yet. I approve.
*Approve & apply. Second agent types, live, about 50 s. Talk over it.*
> A second agent makes exactly those changes, live, right now. Then Frontdesk reads the booking back and checks every field. It doesn't take the agent's word for it.
*✓ All changes verified.* All green. Reply sent.

(Only Apply runs live, ~45–50 s, 51–55 s from the click, which fits the 80 s slot. Click **Reset demo** at least 6 min before going on stage, so E1–E5 are analysed in time. DEMO.md has the checklist and the fallback if E1 isn't ready.)

### 2:10 Safety (20 s)
*Click Martin Grant → Handle with agent, live, ~40–50 s (or show the result if you started it right after Approve & apply on E1).*
> Not everything should be automated. Martin wants a refund and threatens a chargeback.
> The agent reads the booking, sees "non-refundable", and stops: needs a human. It changed nothing, and it drafts a holding reply.

### 2:30 Impact + vision (30 s)
> `TODO(sister)`: "N emails a day × M minutes is H hours of a receptionist's day." *Until then:* "That's hours of a receptionist's day, given back to the guests in front of them."
> And because it works through the screen, it isn't tied to our demo system. Here's the same agent, with the same instructions, in HotelDruid, a real open-source hotel system we didn't build. *(Show the ~20 s T39 clip.)* Note saved, old comment kept, checked by code, in about 70 seconds. Any booking software a person can use, Frontdesk can use.
> Frontdesk: guest emails in, booking changes made, and the receptionist stays in charge.

---

## Numbers you can stand behind (for Q&A)
All of these come from `experiments/REPORT_T22.md` (T22 + T23), `REPORT_T25.md`, `REPORT_T20.md` and `REPORT_T39.md`:
- **Time:** **Apply about 45–50 s, under a minute**. CP2 on the deployed console: 3/3 E1 runs verified, 48/45/48 s of agent time, 51–55 s from the click. T25: 42–46 s, `experiments/REPORT_T25.md`. Analyse (~40–50 s) runs in the background when the email arrives, so the receptionist finds the approval card already waiting. About 25 s of each run is the cloud browser starting.
- **Safety:** the refund email went to "needs a human" in **9/10** runs, and no run changed the PMS during Analyse. In T22, the one run where the agent edited a different booking had no booking reference (a null ref). The console now refuses to apply without a ref.
- **Apply:** when it had the right booking ref and a correct plan, Apply wrote exactly the approved fields every time. The weak part is the **plan** (wrong ETA, a missing note), which is why a human approves and why each field is verified after.
- **Real PMS:** HotelDruid public demo, **3/3** edits verified by code: T20 2/2 at ~120 s, and T39 1/1 at **73 s** with the shipped Apply settings (start_url + low effort), `experiments/REPORT_T39.md`.
- Be honest about plan accuracy: E1 full loop 1/7 before the prompt fixes (T22), 2/3 after (T23; the miss proposed no change, so nothing wrong was written). The approval card is where the receptionist catches the rest.

## Likely questions
- **"What if it gets it wrong?"** Nothing changes until a person approves. Every proposed field is shown as now → proposed with a reason, and it's editable. After Apply, the console reads the PMS back and marks each field ✅ or ❌. It won't let you send a reply if a field failed.
- **"Why not just use the PMS API?"** Most independent hotels don't have one, or it costs more than the hotel. The screen is the one interface every PMS has.
- **"Why not use OPERA's API?"** It exists (Oracle's integration platform, OHIP). But connecting a hotel to it is an integration project, with fees for each hotel. Frontdesk works on day one through the screen the receptionist already uses. It also works on the older PMSs many independents run (HotelDruid replay). *Don't claim we ran on OPERA: we didn't. Don't quote OHIP prices either: we haven't checked them.*
- **"Is it slow?"** The reading happens in the background when the email arrives, so the receptionist doesn't wait for it. After they approve, Apply takes under a minute, and they don't have to watch it. The receptionist spends ~10 seconds approving instead of ~M minutes doing it. `TODO(sister)` for M.
- **"How do I know what the agent did?"** Every run has a **Full replay on H ↗** link. On E1, the "1 · Read booking on arrival" card shows it reading the PMS, read only, before anyone approved anything.
- **"What about privacy / guest data?"** The agent only sees what a receptionist would see, in the hotel's own system. Nothing is sent to the guest without approval.
- **"Does it work on other PMSs?"** Yes: HotelDruid replays (3/3). Adding a PMS means describing its screens in the prompt, not writing an integration.
- **"What's next?"** Read the hotel's real inbox, more request types (cancellations go to a human), and a pilot with one independent hotel.
