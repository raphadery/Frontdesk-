# REPORT T31 (S3): PitfieldDesk deployed on Render

**Public URL: https://pitfielddesk.onrender.com**

Render free web service `pitfielddesk`: root dir `pms`, build `pip install -r requirements.txt`, start `gunicorn app:app`, branch `main` (auto-deploys on push).

## Checked live (from the laptop, 28 Nov)
- `/healthz` → `ok` (0.3 s when awake)
- `/`, `/bookings`, `/bookings?q=okafor`, `/bookings/PH-1042`, `/rooms`, `/availability?date=2026-11-29` → 200
- `/api/bookings`, `/api/rooms`, `/api/audit` → 200; PH-1042 has its seed values (ETA 15:00, room 104)
- `POST /api/reset`: wrong token → 403, right token → 200

## Reset token
Stored only in Render's environment variable **`RESET_TOKEN`** (Render dashboard → pitfielddesk → Environment). It is not in git. The console needs the same value as `PMS_RESET_TOKEN`; Raphaël has it.

## Console settings (S1)
```
PMS_URL=https://pitfielddesk.onrender.com
PMS_RESET_TOKEN=<value of RESET_TOKEN on Render>
```

## Caveats
- **Free tier sleeps** after ~15 min idle; the first request then takes ~30–60 s. Ping `/healthz` 2 min before a demo or agent run.
- **Disk is not persistent**: a redeploy or restart reseeds the DB. That's fine (same as a reset), but **any push to `main` redeploys the PMS** and wipes edits mid-rehearsal.
- Not tested yet: an H agent session driving the live site (S3 has 0 H sessions). S1's Checkpoint 1 Analyse run on E1 covers it.
