# REPORT T30 (S3): PitfieldDesk PMS

**Status: works locally, all tests pass** (`.venv\Scripts\python pms\test_pms.py`).
Run locally: `.venv\Scripts\python pms\app.py` → http://127.0.0.1:5001

## What's built (SPEC §6)
- Flask + SQLite (stdlib `sqlite3`), server-rendered HTML, **no JavaScript**. Dated "v3.2" look.
- Pages: `/` (arrivals/departures today + search), `/bookings?q=`, `/bookings/<ref>` (edit form → POST → redirect with green **"Booking saved"** banner, `id="saved-banner"`), `/rooms` (housekeeping grid), `/availability?date=YYYY-MM-DD`.
- Validation errors show a red **"Booking NOT saved"** banner and change nothing: bad ETA format, bad dates, departure ≤ arrival, room/type mismatch, room double-booking.
- JSON API: `GET /api/bookings`, `GET /api/bookings/<ref>`, `GET /api/rooms`, `GET /api/audit?since=<iso>`, `POST /api/reset` (header `X-Reset-Token`), `GET /healthz`.
- Every saved field change goes to the audit log (UTC ISO timestamps).
- "Today" is fixed to **2026-11-28** (`PMS_TODAY` env to change), so the demo data never goes stale.

## Field names (form `name=` = JSON key; console `_norm(label)` matches them)
`guest_name, email, phone, adults, children, room_type, room_no, arrival_date, departure_date, eta, early_check_in, late_checkout, cot, extra_bed, notes` + read-only `ref, status, rate, nights`.
Checkboxes are JSON booleans. Form labels: "ETA (HH:MM)", "Early check-in", "Cot", "Children", "Departure date", "Notes".
⚠️ For the console's verify step, a plan field "ETA" → `eta` ✅, "Early check-in" → `early_check_in` ✅, "Departure date" → `departure_date` ✅. A label like "ETA (HH:MM)" would **not** match: S1 should tell the agent to use the short names.

## Seed data (26 bookings, 20 rooms; matches `console/data/emails.json`)
| Scenario | Ref | Facts |
|---|---|---|
| E1 Dupont | PH-1042 | Room 104 Double, arrives 28 Nov → 30 Nov, ETA 15:00. Room 104 **Dirty, ready 11:30** |
| E2 Okafor | PH-1048 | Room 107, arrives today, ETA 18:00. Footer says reception 07:00–22:00, key safe after |
| E3 Patel | PH-1057 | Room 302 Family, 30 Nov → 3 Dec, 2 adults, 0 children, no cot |
| E4 Novak | PH-1039 | Room 205 Twin, in house, departs 29 Nov. Night of 29 Nov: **only Twin free = 205** (1/6). +1 night saves OK; +2 nights is refused (205 booked from 30 Nov) |
| E5 Rossi | PH-1063 | Room 108, 29 Nov → 2 Dec, notes empty |
| E6 Grant | PH-1071 | Room 203 Twin, in house, notes "Prepaid, non-refundable rate…" |

## Next
T31: deploy on Render (needs Raphaël's account). Dependencies in `pms/requirements.txt` (flask, gunicorn).
