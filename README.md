# Computer Use Agents Hackathon – London Edition

> Project name: TBD (rename the repo once chosen)

**Brief:** find a customer frustration, build an agent that removes it, and demo it live.
Built with [H Company's Agents API](https://hub.hcompany.ai/agents-api/overview): agents that use software the way people do, across browsers and apps, with no integrations needed.

## What it does
_~100 words: what we built and the customer frustration it removes._

## Links
- Live product: TBD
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
