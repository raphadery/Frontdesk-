# Submission draft (S2, for S1 / Raphaël to paste)

This is a draft. S1 owns `README.md`, so copy whatever is useful from here.
`TODO` marks facts that don't exist yet: URLs, the console run command, and the sister's numbers.

The showcase builds its entry page from the public GitHub repo. For example, Refundit's page shows its licence, star count and the clone/run commands from its README. So the README is the showcase text, and it needs a `LICENSE` file (MIT) and an `.env.example`, which already exists.

---

## 1. Showcase form fields

**Name:** Frontdesk

**Tagline (one line, ~120 characters):**
> Reads hotel guests' emails, makes the change in the hotel's old booking software like a receptionist, and waits for approval.

Shorter alternative:
> Guest emails in, booking changes made: an agent that works the hotel's booking software from its screen.

**What it does (~100 words, also the README's "What it does"):**
> Receptionists at independent hotels spend hours a day on guest emails: "Can we check in early?", "We'll land late", "Can we add a cot?". Each one means finding the booking in old software with no API, checking the room, editing the booking and writing a reply, all by hand. Frontdesk does that work. An H agent opens the hotel's booking software in a real browser, finds the booking, checks the housekeeping grid or availability, and proposes exact changes and a reply. Nothing changes until the receptionist approves it. A second agent then makes the change, and Frontdesk checks every field afterwards. Anything it can't handle, such as a refund complaint, goes to a person.

(About 115 words. To get under 100, drop the sentence "Each one means… by hand.")

**How it works (numbered steps, the same shape as other entries):**
1. **Inbox.** Guest emails arrive in the Frontdesk console. Code pulls out the booking reference or guest name.
2. **Analyse (read only).** An H agent opens PitfieldDesk, a 2000s-style booking system with no API. It finds the booking, checks room status or availability, and returns a structured plan: field changes, a draft reply, and whether a person is needed.
3. **Approve.** The receptionist sees each change (current → proposed, with a reason). They can edit the reply, then approve or reject.
4. **Apply.** A second, narrow agent session makes exactly the approved changes in the booking form and saves.
5. **Verify.** The console reads the booking back and ticks each change ✅ or ❌. The agent saying "done" is not taken as proof.
6. **Reply.** The approved reply goes to the outbox. Requests the agent shouldn't handle (refunds, complaints) are flagged for a person, and nothing is changed.

**Built with:** Python · FastAPI · Flask + SQLite · H Company Agents API (`h/web-surfer-flash`) · Render

**Links:**
- Open the app: `TODO console URL on Render`
- Code: `TODO https://github.com/<user>/<repo>`
- Demo video: `TODO YouTube (unlisted) / Loom link`
- Event tag: Computer Use Agents Hackathon, London (pick it from the form's list if there is one)

**Why it needs computer use (for the judges' 25% criterion, optional extra paragraph):**
> Most independent hotels run booking software that has no API, or one only big chains pay to use. Integration tools skip these hotels, so the only interface is the screen a receptionist uses. Frontdesk works through that screen, so it can work with any booking system, old or new.

---

## 2. README sections (proposed replacement text)

### Top of the README
```markdown
# Frontdesk

> Guest emails in, booking changes made. An agent that works the hotel's booking software from its screen,
> and changes nothing until the receptionist approves.

Built at the Computer Use Agents Hackathon, London (28 Nov 2026), with
[H Company's Agents API](https://hub.hcompany.ai/agents-api/overview).
```

### Links
```markdown
## Links
- Live console: TODO
- Demo booking system (PitfieldDesk): TODO
- Demo video: TODO
- Showcase: TODO
```

### Run it
Assumes the console entry point will be `console/app.py` exposing `app`. Check against T10 and fix before pasting.

````markdown
## Run it

Needs Python 3.11+ and an H API key (platform.hcompany.ai → Settings → API keys).

```powershell
git clone https://github.com/TODO/TODO.git
cd TODO
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env    # then paste your HAI_API_KEY into .env
```

**1. Booking system (PitfieldDesk).** H's cloud browser can't reach localhost, so for real agent runs the PMS must be at a public URL (we use Render: root dir `pms/`, start command `gunicorn app:app`, env `RESET_TOKEN`). To look at it locally:

```powershell
cd pms
..\.venv\Scripts\python app.py      # TODO: confirm with S3
```

**2. Console.**

```powershell
$env:FRONTDESK_AGENT = "mock"   # simulated agent, no H credits used
.\.venv\Scripts\python -m uvicorn console.app:app --reload   # TODO: confirm module path
```

Open http://localhost:8000. To use real agents, set `FRONTDESK_AGENT=h` and `PMS_URL=<your public PitfieldDesk URL>` (TODO: confirm env var name).

**Reset the demo data:** `POST /api/demo/reset` in the console, or `POST <PMS>/api/reset` with header `X-Reset-Token`.
````

### Project layout (optional)
```markdown
## Layout
- `console/`: FastAPI backend and one-page UI (inbox, approval card, live agent log, verification)
- `pms/`: PitfieldDesk v3.2, a deliberately old-style hotel booking system (Flask + SQLite, plain HTML forms)
- `experiments/`: feasibility tests and reliability runs (H agent success rates, timings, replay links)
```

---

## 3. Before going public (checklist)
- [ ] `git log --all -- .env` shows nothing (`.env` was never committed)
- [ ] Add `LICENSE` (MIT) so the showcase shows a licence
- [ ] Replace the README "Run it" placeholder (`smoke_test.py`) with section 2 above
- [ ] Fill every `TODO` URL; check the Render services are awake (`/healthz`)
- [ ] Remove the hackathon "Submission checklist" and "Judging weights" from the public README, or move them to NOTES
- [ ] Optional: add the sister's real numbers to "What it does" if she answered (SPEC §11)
