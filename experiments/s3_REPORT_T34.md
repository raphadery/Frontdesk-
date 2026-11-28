# REPORT T34 (S3): demo reset tested end to end on the deployed services

**Result: PASS** (28 Nov, ~12:30 UTC). No H runs were started; I checked first that none were running.

## Steps
1. PMS `/healthz` → `ok`. Console `/api/config` → agent `h`, PMS URL correct.
2. `POST https://frontdesk-console.onrender.com/api/demo/reset` → **200 `{"ok":true,"pms_reset":200}`** (0.6 s).
3. The PMS was compared field by field with `pms/seed.py` (loaded into an in-memory DB): **26/26 bookings, no field differences; 20/20 rooms, status + ready time identical; audit log empty.**
4. To prove the reset really reverts edits (the audit was already empty before step 2): I edited PH-1042 by a plain form POST (ETA 15:00 → 11:30, Early check-in ticked) → audit had 2 rows → console reset → **200, `pms_reset: 200`** → PH-1042 back to ETA 15:00, early check-in off, audit empty.
5. Console inbox after reset: E1–E6 all `new`.

## Not proven
- **The console-side clear**: the inbox was already all `new` before the reset, so this doesn't show that the reset clears a used inbox. Check it once after a real run.
- **After T14** (console password), `/api/demo/reset` will need the credentials too: `curl -u user:pass -X POST .../api/demo/reset`.
