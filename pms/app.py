"""PitfieldDesk v3.2: a stand-in for an old hotel PMS (The Pitfield, London N1).

Plain server-rendered HTML forms, no JavaScript, so a computer-use agent can drive it.
JSON API under /api/ is for the Frontdesk console only (verify, audit, reset).

Run locally:  .venv\\Scripts\\python pms\\app.py        (http://127.0.0.1:5001)
Production:   gunicorn app:app   (root dir pms/, env RESET_TOKEN)
Env: PMS_DB (sqlite path), RESET_TOKEN, PMS_TODAY (default 2026-11-28, the demo day).
"""

import hmac
import os
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone

from flask import Flask, abort, g, jsonify, redirect, render_template, request, url_for

import seed

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.getenv("PMS_DB", os.path.join(HERE, "pitfield.db"))
TODAY = date.fromisoformat(os.getenv("PMS_TODAY", seed.TODAY))
ROOM_TYPES = ["Double", "Twin", "Family"]
FLAGS = [("early_check_in", "Early check-in"), ("late_checkout", "Late checkout"),
         ("cot", "Cot"), ("extra_bed", "Extra bed")]
LABELS = {"guest_name": "Guest name", "email": "Email", "phone": "Phone", "adults": "Adults", "children": "Children",
          "room_type": "Room type", "room_no": "Room no.", "arrival_date": "Arrival date",
          "departure_date": "Departure date", "eta": "ETA", "notes": "Notes", **dict(FLAGS)}
EDITOR_LABEL = os.getenv("PMS_EDITOR_LABEL", "Frontdesk agent")
TITLES = {"mr", "mrs", "ms", "miss", "dr", "mx", "prof", "sir", "madam"}
EDITABLE = ["guest_name", "email", "phone", "adults", "children", "room_type", "room_no",
            "arrival_date", "departure_date", "eta", "notes"] + [k for k, _ in FLAGS]

app = Flask(__name__)


# ---------------------------------------------------------------- database
def db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def _close(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(force: bool = False) -> None:
    if force or not os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        seed.load(conn)
        conn.close()


def booking_dict(row: sqlite3.Row) -> dict:
    b = dict(row)
    for k, _ in FLAGS:
        b[k] = bool(b[k])
    b["nights"] = (date.fromisoformat(b["departure_date"]) - date.fromisoformat(b["arrival_date"])).days
    return b


def get_booking(ref: str) -> dict | None:
    row = db().execute("SELECT * FROM bookings WHERE upper(ref)=upper(?)", (ref.strip(),)).fetchone()
    return booking_dict(row) if row else None


def free_rooms(night: date, exclude_ref: str | None = None) -> list[sqlite3.Row]:
    """Rooms with no live booking covering the night of `night`."""
    n = night.isoformat()
    return db().execute(
        """SELECT * FROM rooms WHERE room_no NOT IN (
               SELECT room_no FROM bookings WHERE status != 'Cancelled'
               AND arrival_date <= ? AND departure_date > ? AND ref != ?)
           ORDER BY room_no""",
        (n, n, exclude_ref or ""),
    ).fetchall()


# ---------------------------------------------------------------- pages
@app.context_processor
def _globals():
    return {"today": TODAY, "now": datetime.now().strftime("%H:%M")}


@app.get("/")
def home():
    t = TODAY.isoformat()
    arrivals = db().execute("SELECT * FROM bookings WHERE arrival_date=? AND status!='Cancelled' ORDER BY eta", (t,)).fetchall()
    departures = db().execute("SELECT * FROM bookings WHERE departure_date=? AND status!='Cancelled' ORDER BY room_no", (t,)).fetchall()
    in_house = db().execute(
        "SELECT count(*) FROM bookings WHERE status='Checked in' AND arrival_date<=? AND departure_date>?", (t, t)
    ).fetchone()[0]
    return render_template("home.html", arrivals=[booking_dict(r) for r in arrivals],
                           departures=[booking_dict(r) for r in departures], in_house=in_house)


@app.get("/bookings")
def bookings():
    q = (request.args.get("q") or "").strip()
    # Every word must match ref, name or email; titles are ignored ("Mr Okafor" finds Daniel Okafor).
    words = [w for w in re.split(r"[\s,]+", q) if w and w.lower().rstrip(".") not in TITLES]
    sql, args = "SELECT * FROM bookings", []
    if words:
        sql += " WHERE " + " AND ".join("(ref LIKE ? OR guest_name LIKE ? OR email LIKE ?)" for _ in words)
        for w in words:
            args += [f"%{w}%"] * 3
    rows = db().execute(sql + " ORDER BY arrival_date, ref", args).fetchall()
    return render_template("bookings.html", rows=[booking_dict(r) for r in rows], q=q)


def last_save(ref: str, stamp: str) -> list[dict]:
    rows = db().execute("SELECT field, old, new FROM audit WHERE ref=? AND ts=? ORDER BY id", (ref, stamp)).fetchall()
    return [{"key": r["field"], "label": LABELS.get(r["field"], r["field"]),
             "old": pretty(r["field"], r["old"]), "new": pretty(r["field"], r["new"])} for r in rows]


def last_changed(ref: str) -> dict | None:
    """Latest save of this booking, from the audit log. The PMS can't tell who submitted the form; in the
    demo the Frontdesk agent is the only writer, so every save gets EDITOR_LABEL."""
    row = db().execute("SELECT max(ts) AS ts FROM audit WHERE ref=?", (ref,)).fetchone()
    if not row or not row["ts"]:
        return None
    n = db().execute("SELECT count(*) FROM audit WHERE ref=? AND ts=?", (ref, row["ts"])).fetchone()[0]
    return {"by": EDITOR_LABEL, "time": row["ts"][11:16], "fields": n}  # ts is UTC; London = GMT in Nov


def pretty(field: str, value: str | None) -> str:
    if field in dict(FLAGS):
        return "Yes" if value == "1" else "No"
    return value if value not in (None, "") else "(empty)"


@app.get("/bookings/<ref>")
def booking(ref):
    b = get_booking(ref)
    if not b:
        return render_template("not_found.html", ref=ref), 404
    stamp = request.args.get("saved") or ""
    changes = last_save(b["ref"], stamp) if stamp else []
    return render_template("booking.html", b=b, saved=bool(stamp), changes=changes, last=last_changed(b["ref"]),
                           changed={c["key"] for c in changes},
                           errors=[], room_types=ROOM_TYPES, flags=FLAGS, rooms=all_rooms())


def all_rooms():
    return db().execute("SELECT * FROM rooms ORDER BY room_no").fetchall()


def validate(form, current: dict) -> tuple[dict, list[str]]:
    new, errors = {}, []
    for k in ["guest_name", "email", "phone", "room_type", "room_no", "arrival_date", "departure_date", "eta", "notes"]:
        new[k] = (form.get(k) or "").strip()
    for k in ("adults", "children"):
        try:
            new[k] = int(form.get(k, "0"))
            if new[k] < 0 or new[k] > 6:
                raise ValueError
        except ValueError:
            errors.append(f"{k.capitalize()} must be a number between 0 and 6.")
            new[k] = current[k]
    for k, _ in FLAGS:
        new[k] = 1 if form.get(k) in ("on", "1", "yes", "true") else 0
    if not new["guest_name"]:
        errors.append("Guest name is required.")
    if new["adults"] < 1:
        errors.append("At least 1 adult is required.")
    if new["eta"] and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", new["eta"]):
        errors.append("ETA must be in HH:MM format (24h), e.g. 14:30.")
    try:
        a, d = date.fromisoformat(new["arrival_date"]), date.fromisoformat(new["departure_date"])
        if d <= a:
            errors.append("Departure date must be after arrival date.")
    except ValueError:
        errors.append("Dates must be in YYYY-MM-DD format, e.g. 2026-11-28.")
        a = d = None
    room = db().execute("SELECT * FROM rooms WHERE room_no=?", (new["room_no"],)).fetchone()
    if not room:
        errors.append(f"Room {new['room_no']} does not exist.")
    elif room["room_type"] != new["room_type"]:
        errors.append(f"Room {new['room_no']} is a {room['room_type']} room, not {new['room_type']}.")
    if room and a and d and not errors:
        clash = db().execute(
            """SELECT ref FROM bookings WHERE room_no=? AND ref!=? AND status!='Cancelled'
               AND arrival_date < ? AND departure_date > ?""",
            (new["room_no"], current["ref"], d.isoformat(), a.isoformat()),
        ).fetchone()
        if clash:
            errors.append(f"Room {new['room_no']} is already booked ({clash['ref']}) for some of those nights.")
    return new, errors


@app.post("/bookings/<ref>")
def save_booking(ref):
    b = get_booking(ref)
    if not b:
        abort(404)
    new, errors = validate(request.form, b)
    if errors:
        shown = {**b, **new}
        for k, _ in FLAGS:
            shown[k] = bool(new[k])
        return render_template("booking.html", b=shown, saved=False, errors=errors, changes=[], changed=set(),
                               last=last_changed(b["ref"]),
                               room_types=ROOM_TYPES, flags=FLAGS, rooms=all_rooms()), 400
    stamp = datetime.now(timezone.utc).isoformat(timespec="microseconds")  # unique per save
    conn = db()
    for k in EDITABLE:
        old = int(b[k]) if isinstance(b[k], bool) else b[k]
        if str(old) != str(new[k]):
            conn.execute("INSERT INTO audit(ts, ref, field, old, new) VALUES (?,?,?,?,?)",
                         (stamp, b["ref"], k, str(old), str(new[k])))
    conn.execute(f"UPDATE bookings SET {', '.join(f'{k}=?' for k in EDITABLE)} WHERE ref=?",
                 [new[k] for k in EDITABLE] + [b["ref"]])
    conn.commit()
    return redirect(url_for("booking", ref=b["ref"], saved=stamp))


@app.get("/audit")
def audit_page():
    rows = db().execute(
        """SELECT a.*, b.guest_name FROM audit a LEFT JOIN bookings b ON b.ref = a.ref
           ORDER BY a.id DESC LIMIT 200""").fetchall()
    # One group per save (same ts + ref), newest first, so the projector shows "who changed what, when".
    saves: list[dict] = []
    for r in rows:
        if not saves or (saves[-1]["ts"], saves[-1]["ref"]) != (r["ts"], r["ref"]):
            saves.append({"ts": r["ts"], "time": r["ts"][11:16], "ref": r["ref"], "guest": r["guest_name"] or "",
                          "by": EDITOR_LABEL, "changes": []})
        saves[-1]["changes"].append({"label": LABELS.get(r["field"], r["field"]),
                                     "old": pretty(r["field"], r["old"]), "new": pretty(r["field"], r["new"])})
    for s in saves:
        s["changes"].reverse()  # form order within a save
    return render_template("audit.html", saves=saves)


@app.get("/favicon.ico")
def favicon():
    return "", 204


@app.get("/rooms")
def rooms():
    t = TODAY.isoformat()
    rows = db().execute(
        """SELECT r.*, (SELECT guest_name || ' (' || ref || ')' FROM bookings b WHERE b.room_no=r.room_no
                         AND b.status!='Cancelled' AND b.arrival_date=?) AS arriving
           FROM rooms r ORDER BY room_no""", (t,)).fetchall()
    return render_template("rooms.html", rows=rows)


@app.get("/availability")
def availability():
    raw = request.args.get("date") or TODAY.isoformat()
    try:
        night = date.fromisoformat(raw)
    except ValueError:
        night, raw = TODAY, TODAY.isoformat()
    free = free_rooms(night)
    grouped = {t: [r for r in free if r["room_type"] == t] for t in ROOM_TYPES}
    totals = {t: db().execute("SELECT count(*) FROM rooms WHERE room_type=?", (t,)).fetchone()[0] for t in ROOM_TYPES}
    return render_template("availability.html", night=night, grouped=grouped, totals=totals,
                           prev=night - timedelta(days=1), next=night + timedelta(days=1))


# ---------------------------------------------------------------- JSON API (console only)
@app.get("/api/bookings")
def api_bookings():
    rows = db().execute("SELECT * FROM bookings ORDER BY ref").fetchall()
    return jsonify([booking_dict(r) for r in rows])


@app.get("/api/bookings/<ref>")
def api_booking(ref):
    b = get_booking(ref)
    return jsonify(b) if b else (jsonify({"error": "not found"}), 404)


@app.get("/api/rooms")
def api_rooms():
    return jsonify([dict(r) for r in all_rooms()])


@app.get("/api/audit")
def api_audit():
    since = request.args.get("since") or ""
    ref = (request.args.get("ref") or "").strip().upper()
    sql, args = "SELECT ts, ref, field, old, new FROM audit WHERE ts >= ?", [since]
    if ref:
        sql, args = sql + " AND upper(ref) = ?", args + [ref]
    rows = db().execute(sql + " ORDER BY id", args).fetchall()
    return jsonify([dict(r) for r in rows])


@app.post("/api/reset")
def api_reset():
    token = os.getenv("RESET_TOKEN", "")
    given = request.headers.get("X-Reset-Token", "")
    if not token:
        return jsonify({"error": "reset disabled: RESET_TOKEN not set"}), 503
    if not hmac.compare_digest(token, given):
        return jsonify({"error": "bad token"}), 403
    db().close()
    g.pop("db", None)
    init_db(force=True)
    return jsonify({"ok": True})


@app.get("/healthz")
def healthz():
    return "ok", 200, {"Content-Type": "text/plain"}


init_db()

if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", "5001")), debug=True)
