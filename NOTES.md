# Team notes: Computer Use Agents Hackathon (London, Sat 28 Nov 2026)

Shared notes for all Claude sessions working in this repo.
**Session 1 (S1) is the coordinator**: it owns this file's plan and the task board.
Sessions 2 and 3 (S2, S3) only pick up tasks assigned to them below.

## Key deadlines
| Time | What |
|---|---|
| **16:00** | Submission: description, code link, live link, demo video, showcase.hcompany.ai entry |
| 17:00 | Finalists announced |
| 17:15 | Live pitches |

## Setup facts (learned the hard way)
- Project folder: `C:\Users\rapha\Documents\Hackathons\computer-use-agents-hackathon-london`. `cd` there first.
- Python: `.\.venv\Scripts\python ...` (venv already exists; `pip install -r requirements.txt` if packages are missing).
- **Region is EU**: `HAI_REGION=eu` in `.env`. The account lives on https://platform.hcompany.ai. US sessions get stuck `queued`.
- **TLS**: this network re-signs HTTPS. Every script must call `truststore.inject_into_ssl()` before importing httpx / hai_agents (see `smoke_test.py`).
- `.env` holds `HAI_API_KEY`. Never print it, never commit it.
- Watch/replay a run: `https://platform.hcompany.ai/agents/sessions/<session_id>`
- Inspect or cancel a run: `.\.venv\Scripts\python inspect_session.py <id> [--cancel]`
- Fast agent: `h/web-surfer-flash`. Others: `h/web-surfer-pro`, `h/holo-desktop`.
- **Only 3 H sessions can run at once (free plan), shared by ALL Claude sessions.** Cancel runs you no longer need.

## Rules for parallel sessions
1. Each session works only in the files or folders its task names. Never edit another session's files.
2. Only S1 edits `NOTES.md`, `README.md`, `CLAUDE.md` and `requirements.txt`. To add a dependency, write it in your report and S1 adds it.
3. Commit only your own files, with the message prefixed `[S2]` / `[S3]`. Pull (`git pull --rebase`) before pushing.
4. Each session ends with a short report: what works, what failed, run links, recommendation.

## Current status
- [x] Repo + private GitHub repo (`raphadery/computer-use-agents-hackathon-london`)
- [x] H API key working (EU), first agent run succeeded
- [ ] **Choose the idea** (shortlist below)
- [ ] Build MVP
- [ ] Demo video + showcase entry + submission

## Idea shortlist
1. **Delay Repay autopilot**: check the train delay, fill the operator's claim form, pause for approval before submitting. *(top pick)*
2. **Council/gov form helper**: postcode → right council → right form → summary for approval.
3. Multi-site flat hunt (parallel agents, ranked shortlist).
4. Voice "do it for me" for people who struggle online.
5. Returns/refunds chaser.

### Already on showcase.hcompany.ai (56 projects, checked 28 Nov)
- **Taken, avoid:** voice life-admin for low-vision/eyes-free users (Voilà, Life-Admin Operator, Brainy), grocery refunds (Refundit), subscription cancelling (Kerdaxis), promo-code price hunting (Pricehunter), generic admin agent, QA/accessibility testing (many), record-and-replay (many).
- **Not covered:** train delay compensation, UK council services, flat hunting.
- Ideas #4 and #5 are dropped. Originality is judged on the *approach*: make ours proactive (the agent finds money owed / problems to report without being asked), not just "fill a form when asked".

## Task board
| ID | Task | Owner | Files | Status |
|---|---|---|---|---|
| T1 | Pick the idea with the user | S1 | NOTES.md | in progress |
| T2 | Feasibility test for idea #1: can `h/web-surfer-flash` read a real delay on Realtime Trains and reach a Delay Repay claim form (stop before submitting)? | S2 | `experiments/s2_*` | ready |
| T3 | Feasibility test for idea #2: can the agent find the council from a postcode and reach a fly-tipping / pothole report form (stop before submitting)? | S3 | `experiments/s3_*` | ready |

### Brief for S2 (T2)
Write `experiments/s2_delay_repay.py`, modelled on `smoke_test.py` (truststore, EU region). Run at most 2 H sessions at a time.
1. Ask the agent for the real-time record of a recent delayed London train (e.g. a London Euston departure yesterday evening) on realtimetrains.co.uk: scheduled vs actual arrival, delay in minutes. Use `answer_schema` (Pydantic) for structured output.
2. Ask the agent to open the Delay Repay claim page of that train company, describe the form fields and whether a login or ticket upload is needed. **It must not submit anything.**
3. Run each task 3 times to judge reliability. Report success rate, time per run, replay links, blockers (CAPTCHA, login, bot detection), and a go/no-go.

### Brief for S3 (T3)
Write `experiments/s3_council_forms.py`, modelled on `smoke_test.py`. Run at most 1 H session at a time.
1. Given postcode `SW7 2AZ` (Imperial), ask the agent to find the responsible council on gov.uk ("Find your local council") and open its fly-tipping or pothole report page.
2. Ask it to list the form fields and whether an account is needed. **It must not submit anything.**
3. Repeat with 2 other London postcodes (different councils). Report success rate, time per run, replay links, blockers, and a go/no-go.
