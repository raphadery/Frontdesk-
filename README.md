# Frontdesk: a front-desk agent for independent hotels

Built at the Computer Use Agents Hackathon London with [H Company's Agents API](https://hub.hcompany.ai/agents-api/overview): agents that use software the way people do, with no integrations needed.

## What it does
A guest emails at 7am: "We land early, can we check in at 11? It's our anniversary." In an independent hotel, a receptionist has to read that, open the booking software, find the booking, check housekeeping, retype the request and reply. Their booking software has no API, or one only big chains can pay for, so this is manual. Replies are slow and requests get forgotten.

Frontdesk reads each guest email and uses an H agent to look up the booking in the hotel's own booking software, through its screen. It proposes the changes and a reply. The receptionist approves, the agent makes the edits, and Frontdesk checks the saved booking before the reply goes out.

## Links
- Live product: https://frontdesk-console.onrender.com (console, login required) · demo PMS: https://pitfielddesk.onrender.com
- Demo video: TBD
- Showcase: TBD (showcase.hcompany.ai, required)

## Run it
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env   # then paste your HAI_API_KEY into .env
.\.venv\Scripts\python smoke_test.py --check-only   # key + region check
.\.venv\Scripts\python smoke_test.py                # first real agent run
.\.venv\Scripts\python -m uvicorn console.app:app --reload --port 8000   # Frontdesk console, http://localhost:8000
```
The console uses a simulated agent by default. Set `FRONTDESK_AGENT=h` and `PMS_URL=...` in `.env` to drive the real PMS with H agents.
Other settings: `CONSOLE_PASSWORD` (login, user `frontdesk`), `PMS_RESET_TOKEN` (Reset demo), `FRONTDESK_PREANALYSE=1` (analyse new emails in the background, one at a time; `FRONTDESK_LIVE_EMAILS=E6` are left for a live run).

## Submission checklist (due 16:00)
- [ ] ~100-word description + customer frustration
- [ ] Code link (public, or shared with judges)
- [ ] Live product link
- [ ] Short demo video (backup if the live demo misbehaves)
- [ ] Project on showcase.hcompany.ai (required)

## Judging weights
| Criterion | Weight |
|---|---|
| Use of computer use (agent driving a real interface, not scripted) | 25% |
| Technical execution & reliability (survives repeated runs) | 25% |
| Usefulness & impact | 20% |
| Originality & innovation | 15% |
| UX & user control (oversight) | 10% |
| Demo clarity & Q&A | 5% |

Finalists announced 17:00, live pitches from 17:15.
