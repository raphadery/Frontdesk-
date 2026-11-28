# Xenia: a front-desk agent for independent hotels
*Xenia: the ancient law of hospitality, now in your inbox.* (Xenia is the Greek duty of hospitality to strangers.)

> Guest emails in, booking changes made. An agent that works the hotel's booking software through its screen,
> and changes nothing until the receptionist approves.

Built at the Computer Use Agents Hackathon London (28 Nov 2026) with [H Company's Agents API](https://hub.hcompany.ai/agents-api/overview): agents that use software the way people do, with no integrations needed.

## What it does
A guest emails at 7am: "We land early, can we check in at 11? It's our anniversary." In an independent hotel, a receptionist has to read that, open the booking software, find the booking, check housekeeping, retype the request and reply. Their booking software has no API, or one only big chains can pay for, so this is manual. Replies are slow and requests get forgotten.

Xenia reads each guest email and uses an H agent to look up the booking in the hotel's own booking software, through its screen. It proposes the changes and a reply. The receptionist approves, the agent makes the edits, and Xenia checks the saved booking before the reply goes out.

## Links
- Live product: https://frontdesk-console.onrender.com (login required; judges have the credentials)
- Demo booking system (PitfieldDesk): https://pitfielddesk.onrender.com
- Demo video (4 min, real speed): https://youtu.be/W4p-y2jJZuY
- Showcase: TBD

## How it works
1. **Inbox.** Guest emails arrive in the Xenia console. Code pulls out the booking reference.
2. **Analyse (read only), as soon as the email arrives.** An H agent opens PitfieldDesk, a deliberately old-style booking system with no API, in a real cloud browser. It reads the booking, checks housekeeping or availability, and returns a structured plan: field changes (current → proposed, each with a reason), a draft reply, and whether a person is needed.
3. **Approve.** The receptionist sees the plan and a replay of what the agent did. They can edit any value or the reply, then approve or reject. Nothing has changed in the booking system yet.
4. **Apply.** A second agent with a narrower brief opens that one booking and makes exactly the approved changes.
5. **Verify.** The console reads the booking back through the PMS, ticks each field ✅ or ❌, and checks that no other booking was changed. The reply can only be sent once every check is green.
6. **Needs a human.** Refunds, complaints, payments and cancellations are flagged for a person, with a polite holding reply. The agent changes nothing.

Safety rails: Analyse is read only. Apply refuses to start without a valid booking reference and is told never to open another booking. Verify trusts the PMS, not the agent saying "done".

## Results (28 Nov, deployed services)
- **E1 early check-in, full loop: 3/3** at checkpoint 2, then 3/3 more in rehearsal and after the last fix. All checks green each time; Apply 41–48 s.
- **Regression E2–E6: 5/5** (late arrival, add a cot, extra night, allergy note; the refund went to a human).
- **Real software:** the same Apply step on [HotelDruid](https://www.hoteldruid.com/), an open-source hotel PMS we didn't build: 3/3 edits, each read back and confirmed by code.
- Details and replay links: `experiments/REPORT_T22.md`, `REPORT_T25.md`, `REPORT_T38.md`, `REPORT_T39.md`.

## Run it
Needs Python 3.11+ and an H API key (platform.hcompany.ai → Settings → API keys).

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt -r pms\requirements.txt
copy .env.example .env   # then paste your HAI_API_KEY into .env
.\.venv\Scripts\python smoke_test.py --check-only   # key + region check, no session started
```

**Console with a simulated agent** (no H credits, no PMS needed):
```powershell
.\.venv\Scripts\python -m uvicorn console.app:app --port 8000   # http://localhost:8000
```

**PitfieldDesk locally** (seeds its SQLite database on first start):
```powershell
cd pms; ..\.venv\Scripts\python app.py   # http://localhost:5001
```

**Real H agents.** H's cloud browser can't reach `localhost`, so PitfieldDesk must be on a public URL. We use Render: root dir `pms`, build `pip install -r requirements.txt`, start `gunicorn app:app`, env `RESET_TOKEN`. Then set these for the console (in `.env` or the host's environment):

| Setting | Meaning |
|---|---|
| `FRONTDESK_AGENT=h` | use H agents instead of the simulated one |
| `PMS_URL=https://...` | the public PitfieldDesk URL |
| `PMS_RESET_TOKEN` | same value as the PMS's `RESET_TOKEN`; enables **Reset demo** |
| `CONSOLE_PASSWORD` | HTTP login for the console (user `frontdesk`); empty = no login |
| `FRONTDESK_PREANALYSE=1` | analyse new emails in the background, one at a time |
| `FRONTDESK_LIVE_EMAILS=E6` | emails left for a live Analyse |

## Layout
- `console/`: FastAPI backend and one-page UI (inbox, approval card, live agent screen, verification). `h_agent.py` holds the prompts and the H session handling.
- `pms/`: PitfieldDesk, a deliberately old-style hotel booking system (Flask + SQLite, plain HTML forms, plus a JSON API used only for verification).
- `experiments/`: reliability runs, timings and reports with H replay links.
- `docs/`: demo script and pitch. `SPEC.md` and `NOTES.md`: the build plan and the task board that three parallel Claude Code sessions worked from.

## License
MIT, see [LICENSE](LICENSE).
