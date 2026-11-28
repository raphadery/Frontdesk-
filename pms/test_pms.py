"""Smoke tests for PitfieldDesk (Flask test client, temp DB). Run: .venv\\Scripts\\python pms\\test_pms.py"""

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["PMS_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["RESET_TOKEN"] = "test-token"
sys.path.insert(0, HERE)

import app as pms  # noqa: E402

c = pms.app.test_client()


def form_of(b: dict, **changes) -> dict:
    f = {k: str(b[k]) for k in ["guest_name", "email", "phone", "adults", "children", "room_type", "room_no",
                                "arrival_date", "departure_date", "eta", "notes"]}
    for k, _ in pms.FLAGS:
        if b[k]:
            f[k] = "on"
    for k, v in changes.items():
        if v is None:
            f.pop(k, None)
        else:
            f[k] = v
    return f


# every page renders
for path in ["/", "/bookings", "/bookings?q=dupont", "/bookings/PH-1042", "/rooms",
             "/availability", "/availability?date=2026-11-29", "/healthz", "/api/bookings", "/api/rooms"]:
    r = c.get(path)
    assert r.status_code == 200, (path, r.status_code)
assert c.get("/bookings/PH-9999").status_code == 404
assert b"Claire Dupont" in c.get("/").data  # arrival today
assert b"PH-1042" in c.get("/bookings?q=dupont").data
assert b"Okafor" in c.get("/bookings?q=okafor").data

# scenario facts
rooms = {r["room_no"]: r for r in c.get("/api/rooms").json}
assert rooms["104"]["status"] == "Dirty" and rooms["104"]["ready_at"] == "11:30"
html = c.get("/availability?date=2026-11-29").data.decode()
assert ">205<" in html.replace("<td>205</td>", ">205<"), html  # only free Twin on 29 Nov
twin_row = [line for line in html.splitlines() if "<b>Twin</b>" in line][0]
assert "205" in twin_row and "1 / 6" in twin_row, twin_row
grant = c.get("/api/bookings/PH-1071").json
assert grant["room_no"] == "203" and "non-refundable" in grant["notes"].lower()

# E1: edit ETA, early check-in, notes -> saved banner, JSON updated, audit logged
b = c.get("/api/bookings/PH-1042").json
r = c.post("/bookings/PH-1042", data=form_of(b, eta="11:30", early_check_in="on", notes="Anniversary"),
           follow_redirects=True)
assert r.status_code == 200 and b"Booking saved" in r.data
b2 = c.get("/api/bookings/PH-1042").json
assert b2["eta"] == "11:30" and b2["early_check_in"] is True and b2["notes"] == "Anniversary", b2
audit = c.get("/api/audit?since=2000-01-01").json
assert {a["field"] for a in audit} == {"eta", "early_check_in", "notes"}, audit
html = r.data.decode()
assert "3 changes" in html and "ETA: 15:00 &rarr; <b>11:30</b>" in html and "Early check-in: No &rarr; <b>Yes</b>" in html, html
assert html.count('class="changed"') == 3
assert "Anniversary" in c.get("/audit").data.decode()
# T35: "Last changed by" line, on a plain GET too; absent on an untouched booking
plain = c.get("/bookings/PH-1042").data.decode()
assert 'id="last-changed"' in plain and "Last changed by <b>Frontdesk agent</b> at <b>" in plain and "(3 fields)" in plain, plain
assert 'id="last-changed"' not in c.get("/bookings/PH-1063").data.decode()
audit_html = c.get("/audit").data.decode()
assert "by Frontdesk agent" in audit_html and "Claire Dupont" in audit_html and 'http-equiv="refresh"' in audit_html
assert audit_html.count('class="save') == 1 and audit_html.count('class="f"') == 3
assert len(c.get("/api/audit?ref=ph-1042").json) == 3 and c.get("/api/audit?ref=PH-1057").json == []
# saving again with nothing changed
r = c.post("/bookings/PH-1042", data=form_of(c.get("/api/bookings/PH-1042").json), follow_redirects=True)
assert b"Booking saved (no changes)" in r.data

# search: titles ignored, every word must match
assert b"PH-1048" in c.get("/bookings?q=Mr+Okafor").data
assert b"PH-1048" in c.get("/bookings?q=Daniel+Okafor").data
assert b"No bookings found" in c.get("/bookings?q=Daniel+Novak").data
assert c.get("/favicon.ico").status_code == 204

# E3: children + cot
b = c.get("/api/bookings/PH-1057").json
c.post("/bookings/PH-1057", data=form_of(b, children="1", cot="on"))
b = c.get("/api/bookings/PH-1057").json
assert b["children"] == 1 and b["cot"] is True

# E4: Novak +1 night OK (205 free on 29 Nov), +2 nights clashes with PH-1066
b = c.get("/api/bookings/PH-1039").json
r = c.post("/bookings/PH-1039", data=form_of(b, departure_date="2026-12-01"))
assert r.status_code == 400 and b"already booked" in r.data
r = c.post("/bookings/PH-1039", data=form_of(b, departure_date="2026-11-30"), follow_redirects=True)
assert b"Booking saved" in r.data
assert c.get("/api/bookings/PH-1039").json["nights"] == 5

# validation: bad ETA is rejected and nothing changes
b = c.get("/api/bookings/PH-1048").json
r = c.post("/bookings/PH-1048", data=form_of(b, eta="11.30pm"))
assert r.status_code == 400 and b"HH:MM" in r.data
assert c.get("/api/bookings/PH-1048").json["eta"] == "18:00"

# unticking a checkbox works
b = c.get("/api/bookings/PH-1034").json
c.post("/bookings/PH-1034", data=form_of(b, late_checkout=None))
assert c.get("/api/bookings/PH-1034").json["late_checkout"] is False

# reset
assert c.post("/api/reset").status_code == 403
assert c.post("/api/reset", headers={"X-Reset-Token": "test-token"}).status_code == 200
assert c.get("/api/bookings/PH-1042").json["eta"] == "15:00"
assert c.get("/api/audit").json == []
assert 'id="last-changed"' not in c.get("/bookings/PH-1042").data.decode()
assert "No changes since the last reset" in c.get("/audit").data.decode()
assert len(c.get("/api/bookings").json) == 26

print("all PMS tests passed")
