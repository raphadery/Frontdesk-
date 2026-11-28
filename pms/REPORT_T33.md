# REPORT T33 (S3): Frontdesk console deployed on Render

**Console URL: https://frontdesk-console.onrender.com**
(PMS: https://pitfielddesk.onrender.com)

Render free web service `frontdesk-console`: root dir = repo root, build `pip install -r requirements.txt`,
start `uvicorn console.app:app --host 0.0.0.0 --port $PORT`, branch `main`. No code changes were needed.

Env vars (set in the Render dashboard, never in git): `FRONTDESK_AGENT=h`, `PMS_URL=https://pitfielddesk.onrender.com`,
`PMS_RESET_TOKEN` (= the PMS's `RESET_TOKEN`), `HAI_API_KEY`, `PYTHON_VERSION`.
The SDK defaults to the EU region, so `HAI_REGION` is not needed.

## Checked live (28 Nov, ~11:50 UTC)
- `/` → 200 (0.4 s), `/static/app.js` and `/static/style.css` → 200
- `/api/config` → `{"agent":"h","pms_url":"https://pitfielddesk.onrender.com"}`
- `/api/emails` → 6 emails (E1–E6), all `new`
- The live PMS audit shows a real agent edit on PH-1048 (E2: ETA 18:00 → 23:30 + key-safe note, 11:47 UTC). So an H agent has already driven the deployed PMS end to end.

## Not tested
- **Demo reset** (`POST /api/demo/reset`): not run, because it would have wiped the E2 edit above while S1/S2 were testing. Test it with the console's reset button before the next rehearsal; the response's `pms_reset` should be `200` (a `403` means the token values don't match).
- No H agent run started from the deployed console (S3 has 0 H sessions).

## Caveats
- **Anyone with the URL can start H runs on our key** (shared 3-session limit). Switch to `FRONTDESK_AGENT=mock` if the link is shared widely before judging.
- **Console state is in memory**: it resets when the free instance sleeps (~15 min idle) or restarts. Open the console and `pitfielddesk.onrender.com/healthz` ~1 min before demoing; the first request after sleep takes 30–60 s.
- **Every push to `main` redeploys both services**: the PMS goes back to its seed data and the console inbox resets. Avoid pushing during rehearsal or recording.
