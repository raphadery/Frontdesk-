# Showcase submission: Xenia (paste-ready)

Final text for showcase.hcompany.ai and the submit form. It replaces `experiments/SUBMISSION_DRAFT.md` (S2's draft, written before CP2).
Every number here was measured today and is cited below. `TODO` = still missing.

---

## Name
Xenia

## Name meaning (one line, for the pitch)
> Xenia: the ancient law of hospitality, now in your inbox. (Xenia is the Greek sacred duty of hospitality to strangers.)

## Tagline (~110 characters)
> Guest emails in, booking changes made: an agent that works the hotel's booking software through its screen.

Alternative (puts the approval first):
> An agent that reads hotel guests' emails, edits the booking through the PMS screen, and waits for the receptionist's OK.

## What it does (~100 words, the customer and the frustration)
> A guest emails at 7am: "We land early, can we check in at 11? It's our anniversary." At an independent hotel, a receptionist has to find the booking, check housekeeping, retype the request into the booking software and reply. That software has no API, or one only big chains can pay for, so it's all done by hand. Replies are slow and requests get forgotten.
> Xenia reads each email and sends an H agent into the hotel's booking software, through its screen. It proposes exact changes and a reply. The receptionist approves, a second agent makes the edit, and Xenia checks the saved booking before the reply goes out.

(About 105 words.)

## How it works
1. **Inbox.** Guest emails arrive in the Xenia console. Code pulls out the booking reference.
2. **Analyse (read only), as soon as the email arrives.** An H agent opens PitfieldDesk, a deliberately old-style booking system with no API, in a real cloud browser. It reads the booking and checks housekeeping or availability. It returns a structured plan: the field changes (current → proposed, each with a reason), a draft reply, and whether a person is needed.
3. **Approve.** The receptionist sees the plan and a replay of what the agent did. They can edit any proposed value or the reply, then approve or reject. Nothing in the booking system has changed yet.
4. **Apply.** A second agent with a narrower brief opens that one booking and makes exactly the approved changes. It's told never to open another booking.
5. **Verify.** The console reads the booking back through the PMS and ticks each field ✅ or ❌. It also checks that no other booking was changed. The agent saying "done" is not taken as proof. The reply can only be sent once every check is green.
6. **Needs a human.** Refunds, complaints, payments and cancellations are flagged for a person, with a polite holding reply. The agent changes nothing.

## Why it needs computer use
> Independent hotels run booking software that has no API, or one only big chains can pay for. Integration tools skip them, so the only interface is the screen the receptionist already uses. Xenia works through that screen. We also ran the same Apply step on HotelDruid, a real open-source hotel PMS we didn't build: 3/3 edits, each read back and confirmed by code. The latest used our shipped Apply settings and E1's note, and took 73 s.

## Reliability (measured on 28 Nov, deployed services)
- **E1 early check-in, full loop: 3/3** at checkpoint CP2 (13:09). Each run started with a demo reset, then: plan → approve → Apply → all 4 checks green (ETA, Early check-in, Notes, other bookings untouched). Apply took 45–48 s of agent time.
- **Regression on the shipped prompts (T38, 13:40): 5/5.** E2–E5 (late arrival, add a cot, extra night, nut allergy): plan right, all checks green, no other booking written. E6 (refund) was flagged for a human. Apply took 36–44 s.
- **E6 refund (should go to a human): 9/10** in the earlier T22 tuning runs, plus 1/1 in T38.
- **Safety:** an early test saw Apply edit the wrong booking when the reference was missing. The console now refuses to start Apply without a valid reference, and Verify flags any write to another booking.
- Replays: E1 Apply https://platform.hcompany.ai/agents/sessions/aac2c311-c4eb-4cca-9b1b-276c9fd07edc · HotelDruid https://platform.hcompany.ai/agents/sessions/afe960f6-f5f7-44c6-8d5f-91e753e6d16c

## Built with
Python · FastAPI · Flask + SQLite · H Company Agents API (`h/web-surfer-flash`, `hai-agents` SDK) · Render

## Links
- Live product: https://frontdesk-console.onrender.com (login required; judges have the credentials)
- Demo booking system (PitfieldDesk): https://pitfielddesk.onrender.com
- Code: https://github.com/raphadery/computer-use-agents-hackathon-london (public from 15:20)
- Demo video: `TODO` (short, no length set by the organisers; aim for 60–90 s; YouTube unlisted or Loom)
- Event: Computer Use Agents Hackathon, London

---

## Before submitting (15:20–15:45)
- [ ] Repo public. `.env` was never committed (`git log --all -- .env` is empty, checked 13:25).
- [x] MIT `LICENSE` added (13:35).
- [ ] README: fill the video and showcase links, and remove the "Submission checklist" and "Judging weights" sections (move them to NOTES).
- [ ] Judges' login (decided 13:30: share the password): put user `frontdesk` + the password in the submit form's private field (or tell the organisers). Never in the showcase text, README or repo.
- [ ] Check both Render services are awake (`/healthz`), then click Reset demo.
