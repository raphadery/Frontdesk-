# REPORT T36 (S3): room status on the booking page (NOT deployed)

**Status: done and tested locally. Committed on the local branch `s3-t36` only, which is built on `s3-t35`, so it includes T35. Not on `main`, not pushed.**
`pms/test_pms.py` passes. No H runs were made.

## What it does
Every booking page now shows the booked room's housekeeping state from today's `rooms` table, the same data `/rooms` shows. The line sits between the Status line and the form:

```html
<p class="roomst" id="room-status">Room 104 today: <span class="st-Dirty">Dirty</span>, <b>ready at 11:30</b>. Standard check-in from 15:00. <a href="/rooms">Housekeeping</a></p>
```

Wording by room state:

| Room state | Example booking | Line on the page |
|---|---|---|
| Dirty, with a ready time | E1 PH-1042, room 104 | `Room 104 today: Dirty, ready at 11:30.` |
| Clean or Inspected | E2 PH-1048, room 107 | `Room 107 today: Clean, ready now.` |
| Occupied | E4 PH-1039, room 205 | `Room 205 today: Occupied.` |

Every line ends with `Standard check-in from 15:00. Housekeeping` (a link to /rooms).

Screenshot from a local run of PH-1042: the white boxed line under "Status: Confirmed" reads *Room 104 today: **Dirty, ready at 11:30**. Standard check-in from 15:00.*

Unchanged: `/rooms`, every form field and label, the "Booking saved" banner, and the API. The line sits outside the form, so a save never sends it. It also appears when a save is rejected (the error page).

## Diff (pms/app.py and the templates; the tests add 7 asserts)
```diff
@@ def booking(ref):
-                           changed={c["key"] for c in changes},
+                           changed={c["key"] for c in changes}, room=room_status(b["room_no"]),
+def room_status(room_no: str) -> dict | None:
+    """Today's housekeeping state of a room, same data as /rooms, worded for the booking page."""
+    r = db().execute("SELECT * FROM rooms WHERE room_no=?", (room_no,)).fetchone()
+    if not r:
+        return None
+    if r["status"] == "Dirty" and r["ready_at"]:
+        ready = f"ready at {r['ready_at']}"
+    elif r["status"] in ("Clean", "Inspected"):
+        ready = "ready now"
+    else:
+        ready = ""
+    return {"room_no": r["room_no"], "status": r["status"], "ready": ready}
@@ def save_booking(ref):  (error re-render)
-                               last=last_changed(b["ref"]),
+                               last=last_changed(b["ref"]), room=room_status(b["room_no"]),
templates/booking.html: +1 line (shown above)
templates/base.html:    +1 CSS rule (.roomst)
```

## Risks
1. **Prompt and deploy must change together (S1).** `console/h_agent.py` line 88 still says *"open {pms}/rooms and read the housekeeping status and 'ready at' time of the booked room."* With T36 deployed and the old prompt, nothing breaks: /rooms still works, and the agent may just not need it. The time saved (one fewer page) only comes once S1 changes that line, for example to *"the booking page shows 'Room N today: status, ready at HH:MM'; open /rooms only if it is missing."* A new prompt on the old PMS would send the agent looking for a line that doesn't exist. So deploy the PMS first, then the prompt.
2. **A deploy wipes the PMS data.** Any `pms/**` push redeploys PitfieldDesk and reseeds it (Render free disk). Push only when S1 says no H runs are going.
3. **Model reading, not tested.** The tests prove the HTML is right, not that `h/web-surfer-flash` reads it better than the /rooms table. That needs one E1 run after the deploy (S1/S2's call).
4. **"Today" is a snapshot.** The status is today's housekeeping, even for a future arrival (PH-1057, room 302 on 30 Nov, shows "Clean, ready now"). The word "today" in the line makes that clear. /rooms has the same limit.
5. **Meaning drift.** "Ready at 11:30" is the room's ready time, not a promised check-in time. The line also says "Standard check-in from 15:00", so the agent still has to judge early check-in. The facts haven't changed, only where they are shown.

## To deploy (only when S1 says no H runs are going)
```
git cherry-pick s3-t35 s3-t36     # on main in the shared folder (T35, then T36)
git pull --rebase; git push
```
Then check `/healthz` and `/bookings/PH-1042`, and S1 updates the Analyse prompt.
