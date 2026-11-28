# REPORT T35 (S3): PMS demo polish (NOT deployed yet)

**Status: done, tested locally, committed on the local branch `s3-t35` (commit `2bbb9ce`). Not on `main`, not pushed.**
The commit changes only `pms/app.py`, `pms/templates/{audit,base,booking}.html` and `pms/test_pms.py`. `pms/test_pms.py` passes.

Why a side branch: all sessions commit on `main` in the same folder. A T35 commit on `main` would be pushed by the next S1/S2 push, and any `pms/**` change redeploys the PMS and wipes its data (Render build filter). The branch keeps it out of everyone's pushes.

## What changed
1. **Booking page:** a yellow line above the status, `Last changed by Frontdesk agent at 12:32 (3 fields) · see change log`, taken from the latest audit entry for that booking. It shows on every load (not only right after a save), is absent on untouched bookings, and is gone after a reset. It sits outside the form, and no form field or label changed. The banner still starts with "Booking saved".
2. **`/audit` change log, readable on a projector:** one block per save (time · booking ref · guest name · "by Frontdesk agent"), the newest outlined in yellow, 20 px text, old value struck through in red → new value in bold green. It auto-refreshes every 10 s (meta refresh, no JS), so it can stay open on a second screen during the demo. The bigger styles apply only to this page.

## Honest limitation
The PMS can't tell who submitted the form, so **every save is labelled "Frontdesk agent"** (env `PMS_EDITOR_LABEL` changes the text). That is true in the demo flow, where only the agent edits the PMS. Real attribution would need the console's apply prompt to pass a marker (S1's files): a follow-up only if wanted.

Times are UTC, which equals London time today (GMT).

## To deploy (when S1 says no H runs are going)
```
git cherry-pick s3-t35     # on main, in the shared folder
git pull --rebase; git push
```
The push redeploys the PMS (~1 min) and resets its data to the seed. Then check `/healthz`, `/audit` and a booking page.
