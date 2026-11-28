"""Frontdesk console: FastAPI backend (SPEC section 7).

Run:  .\\.venv\\Scripts\\python -m uvicorn console.app:app --reload --port 8000
Env:  FRONTDESK_AGENT=mock|h   PMS_URL=https://...   PMS_RESET_TOKEN=...
"""

from __future__ import annotations

import base64
import copy
import json
import secrets
import threading
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any

try:  # OS certificate store (this network re-signs HTTPS)
    import truststore

    truststore.inject_into_ssl()
except ImportError:  # pragma: no cover
    pass

import httpx  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from fastapi.responses import FileResponse, Response  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from .agent import Run, make_agent  # noqa: E402
from .mock_data import FALLBACK_EMAILS  # noqa: E402

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT.parent / ".env")

AGENT_KIND = os.getenv("FRONTDESK_AGENT", "mock").lower()
PMS_URL = os.getenv("PMS_URL", "").rstrip("/")
PMS_RESET_TOKEN = os.getenv("PMS_RESET_TOKEN", "")

# Pre-analyse on arrival (T15): new emails are analysed in the background, one at a time, so on stage
# only Apply runs live. Off by default: a sleeping Render instance would re-spend H runs on every wake-up.
PREANALYSE = os.getenv("FRONTDESK_PREANALYSE", "0").lower() in ("1", "true", "yes", "on")
LIVE_EMAILS = {e.strip() for e in os.getenv("FRONTDESK_LIVE_EMAILS", "E6").split(",") if e.strip()}  # left for a live Analyse
CONSOLE_PASSWORD = os.getenv("CONSOLE_PASSWORD", "")  # empty = no login (local dev)
CONSOLE_USER = "frontdesk"

app = FastAPI(title="Frontdesk console")


@app.middleware("http")
async def require_login(request: Request, call_next):
    """HTTP Basic login on everything but /healthz, so a public URL can't spend our H key."""
    if CONSOLE_PASSWORD and request.url.path != "/healthz":
        ok = False
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("basic "):
            try:
                user, _, pwd = base64.b64decode(auth[6:]).decode("utf-8").partition(":")
                ok = (secrets.compare_digest(user, CONSOLE_USER)
                      and secrets.compare_digest(pwd.encode(), CONSOLE_PASSWORD.encode()))
            except Exception:  # noqa: BLE001
                ok = False
        if not ok:
            return Response("Login required", status_code=401,
                            headers={"WWW-Authenticate": 'Basic realm="Frontdesk", charset="UTF-8"'})
    return await call_next(request)


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/healthz")
def healthz() -> dict[str, bool]:
    return {"ok": True}

agent = make_agent(AGENT_KIND)

# ---------------------------------------------------------------- state
# Email states: new, analysing, awaiting_approval, applying, verifying, verified,
#               sent, needs_human, rejected, error
EMAILS: dict[str, dict[str, Any]] = {}
RUNS: dict[str, Run] = {}


def load_emails() -> list[dict[str, Any]]:
    path = ROOT / "data" / "emails.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        return data["emails"] if isinstance(data, dict) else data
    return copy.deepcopy(FALLBACK_EMAILS)


def reset_state() -> None:
    EMAILS.clear()
    RUNS.clear()
    for e in load_emails():
        EMAILS[e["id"]] = {
            "email": e,
            "state": "new",
            "plan": None,
            "approved_plan": None,
            "analyse_run": None,
            "apply_run": None,
            "checks": None,
            "sent_reply": None,
            "pre_analysed": False,
            "updated": time.time(),
        }


reset_state()


def get_email(email_id: str) -> dict[str, Any]:
    if email_id not in EMAILS:
        raise HTTPException(404, f"unknown email {email_id}")
    return EMAILS[email_id]


def set_state(item: dict[str, Any], state: str) -> None:
    item["state"] = state
    item["updated"] = time.time()


def public_item(item: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in item.items()}


# ---------------------------------------------------------------- models
class Change(BaseModel):
    field: str
    current: str | None = None
    proposed: str
    reason: str | None = None


class ApprovedPlan(BaseModel):
    booking_ref: str | None = None
    changes: list[Change] | None = None
    draft_reply: str


class SendBody(BaseModel):
    reply: str | None = None


# ---------------------------------------------------------------- routes
@app.get("/")
def index() -> FileResponse:
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/config")
def config() -> dict[str, Any]:
    return {"agent": AGENT_KIND, "pms_url": PMS_URL or None, "preanalyse": PREANALYSE}


@app.get("/api/emails")
def list_emails() -> list[dict[str, Any]]:
    items = sorted(EMAILS.values(), key=lambda i: i["email"].get("received_at", ""))
    return [public_item(i) for i in items]


@app.post("/api/emails/{email_id}/analyse")
def analyse(email_id: str) -> dict[str, Any]:
    item = get_email(email_id)
    with _start_lock:
        if item["state"] in ("analysing", "applying"):
            raise HTTPException(409, "a run is already in progress for this email")
        return {"run_id": _start_analyse(item, pre=False)}


_start_lock = threading.Lock()


def _start_analyse(item: dict[str, Any], pre: bool) -> str:
    run = agent.start("analyse", item["email"])
    RUNS[run.id] = run
    item.update(analyse_run=run.id, plan=None, approved_plan=None, apply_run=None, checks=None, pre_analysed=pre)
    set_state(item, "analysing")
    return run.id


def _preanalyse_loop() -> None:
    """Background worker: advance finished runs, and when no run is going, analyse the next new email.
    Never more than one run of ours at a time, so a live Apply on stage always gets its slot first."""
    while True:
        time.sleep(2)
        try:
            busy = False
            for run in list(RUNS.values()):
                if run.status == "running":
                    agent.poll(run)
                    busy = busy or run.status == "running"
                item = EMAILS.get(run.email_id)
                if item and run.status != "running":
                    on_run_finished(item, run)
            if busy:
                continue
            with _start_lock:
                nxt = next((i for i in sorted(EMAILS.values(), key=lambda i: i["email"].get("received_at", ""))
                            if i["state"] == "new" and i["email"]["id"] not in LIVE_EMAILS), None)
                if nxt:
                    _start_analyse(nxt, pre=True)
        except Exception as exc:  # noqa: BLE001  keep the worker alive
            print("preanalyse:", exc, flush=True)


if PREANALYSE:
    threading.Thread(target=_preanalyse_loop, daemon=True, name="preanalyse").start()


@app.post("/api/emails/{email_id}/apply")
def apply(email_id: str, body: ApprovedPlan) -> dict[str, Any]:
    item = get_email(email_id)
    if item["state"] != "awaiting_approval":
        raise HTTPException(409, f"email is {item['state']}, not awaiting approval")
    plan = body.model_dump()
    plan["booking_ref"] = (_valid_ref(plan.get("booking_ref")) or _valid_ref((item["plan"] or {}).get("booking_ref"))
                           or _valid_ref(item["email"].get("booking_ref")))
    if plan.get("changes") and not plan["booking_ref"]:
        raise HTTPException(422, "no booking reference: cannot apply changes")
    item["approved_plan"] = plan
    if not plan.get("changes"):  # nothing to change in the PMS: go straight to reply
        item["checks"] = []
        set_state(item, "verified")
        return {"run_id": None}
    run = agent.start("apply", item["email"], plan)
    RUNS[run.id] = run
    item["apply_run"] = run.id
    set_state(item, "applying")
    return {"run_id": run.id}


@app.post("/api/emails/{email_id}/reject")
def reject(email_id: str) -> dict[str, Any]:
    item = get_email(email_id)
    set_state(item, "rejected")
    return public_item(item)


@app.get("/api/runs/{run_id}")
def get_run(run_id: str) -> dict[str, Any]:
    run = RUNS.get(run_id)
    if not run:
        raise HTTPException(404, "unknown run")
    agent.poll(run)
    item = EMAILS.get(run.email_id)
    if item and run.status != "running":
        on_run_finished(item, run)
    return run.public()


@app.get("/api/runs/{run_id}/screen/{n}")
def run_screen(run_id: str, n: int) -> Response:
    """One agent screenshot, already downloaded by the agent runner (the H API key never reaches the browser)."""
    run = RUNS.get(run_id)
    if not run or not 0 <= n < len(run.screens):
        raise HTTPException(404, "no such screenshot")
    return Response(run.screens[n], media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})


@app.post("/api/runs/{run_id}/cancel")
def cancel_run(run_id: str) -> dict[str, Any]:
    run = RUNS.get(run_id)
    if not run:
        raise HTTPException(404, "unknown run")
    agent.cancel(run)
    item = EMAILS.get(run.email_id)
    if item:
        set_state(item, "new" if run.kind == "analyse" else "awaiting_approval")
    return run.public()


def _valid_ref(v: Any) -> str | None:
    """A real booking reference, or None: agents return null, "None" or "null" (T22)."""
    s = str(v or "").strip().upper()
    return s if re.fullmatch(r"PH-\d{3,5}", s) else None


def _ref_from_plan(plan: dict[str, Any]) -> str | None:
    """Recover the booking ref from the agent's own facts, e.g. 'Booking PH-1039: Tomas Novak…'."""
    refs = {m.upper() for f in (plan.get("facts") or []) for m in re.findall(r"\bPH-\d{3,5}\b", str(f), re.I)}
    return refs.pop() if len(refs) == 1 else None


_finish_lock = threading.Lock()


def on_run_finished(item: dict[str, Any], run: Run) -> None:
    with _finish_lock:  # the UI poll and the pre-analyse worker can both get here
        _on_run_finished(item, run)


def _on_run_finished(item: dict[str, Any], run: Run) -> None:
    if run.kind == "analyse" and item["state"] == "analysing":
        if run.status == "done" and run.result:
            run.result["booking_ref"] = (_valid_ref(run.result.get("booking_ref"))  # agents often leave it null
                                         or _valid_ref(item["email"].get("booking_ref")) or _ref_from_plan(run.result))
            item["plan"] = run.result
            set_state(item, "needs_human" if run.result.get("needs_human") else "awaiting_approval")
        else:
            set_state(item, "error")
    elif run.kind == "apply" and item["state"] == "applying":
        if run.status == "done":
            set_state(item, "verifying")
            item["checks"] = verify_changes(item)
            set_state(item, "verified")
        else:
            set_state(item, "error")


# ---------------------------------------------------------------- verify (T13)
def _norm(s: Any) -> str:
    s = str(s if s is not None else "").split("(")[0]  # "ETA (HH:MM)" -> "ETA"
    return s.strip().lower().replace(".", "").replace("-", "_").replace(" ", "_")


# Form labels that don't normalise to the PMS JSON key on their own.
FIELD_ALIASES = {"room_no": "room_no", "room": "room_no", "room_number": "room_no",
                 "check_in_time": "eta", "arrival_time": "eta", "note": "notes",
                 "early_checkin": "early_check_in", "late_check_out": "late_checkout",
                 "arrival": "arrival_date", "departure": "departure_date"}


def _value_matches(expected: str, actual: Any) -> bool:
    if isinstance(actual, bool):
        return actual == (_norm(expected) in ("yes", "true", "1", "on", "checked"))
    exp, act = str(expected).strip().lower(), str(actual if actual is not None else "").strip().lower()
    return exp == act or (len(exp) > 3 and exp in act)


def verify_changes(item: dict[str, Any]) -> list[dict[str, Any]]:
    plan = item["approved_plan"] or {}
    changes = plan.get("changes") or []
    if not PMS_URL:
        return [{"field": c["field"], "expected": c["proposed"], "actual": "(mock)", "ok": True} for c in changes]
    ref = plan.get("booking_ref") or item["email"].get("booking_ref")
    try:
        r = httpx.get(f"{PMS_URL}/api/bookings/{ref}", timeout=20)
        r.raise_for_status()
        booking = r.json()
    except Exception as exc:  # noqa: BLE001
        return [{"field": c["field"], "expected": c["proposed"], "actual": f"PMS error: {exc}", "ok": False}
                for c in changes]
    keys = {_norm(k): k for k in booking}
    checks = []
    for c in changes:
        n = _norm(c["field"])
        key = keys.get(n) or keys.get(FIELD_ALIASES.get(n, ""))
        actual = booking.get(key) if key else None
        checks.append({"field": c["field"], "expected": c["proposed"],
                       "actual": actual if key else "(field not found)",
                       "ok": bool(key) and _value_matches(c["proposed"], actual)})
    other = _other_booking_writes(item, ref)
    if other is not None:
        checks.append({"field": "Other bookings", "expected": "untouched",
                       "actual": ", ".join(other) if other else "untouched", "ok": not other})
    return checks


def _other_booking_writes(item: dict[str, Any], ref: str) -> list[str] | None:
    """Writes the PMS audit log shows on any OTHER booking since the apply run started (T22 safety finding).
    None if it can't be checked."""
    run = RUNS.get(item.get("apply_run") or "")
    if not run:
        return None
    try:
        r = httpx.get(f"{PMS_URL}/api/audit", timeout=20)
        r.raise_for_status()
        rows = r.json()
    except Exception:  # noqa: BLE001
        return None
    since = run.started - 5  # small margin for clock skew
    # T40: several Applies can run at once. A write that another email's approved Apply made to ITS booking, on a
    # field the receptionist approved there, is not this run's doing. Anything else still counts.
    expected: dict[str, set[str]] = {}
    for other_item in EMAILS.values():
        if other_item is item or not other_item.get("apply_run"):
            continue
        op = other_item.get("approved_plan") or {}
        oref = str(op.get("booking_ref") or "").upper()
        if oref:
            expected.setdefault(oref, set()).update(
                FIELD_ALIASES.get(_norm(c.get("field")), _norm(c.get("field"))) for c in op.get("changes") or [])
    hits: dict[str, set[str]] = {}
    for row in rows if isinstance(rows, list) else []:
        try:
            ts = datetime.fromisoformat(str(row.get("ts"))).timestamp()
        except ValueError:
            continue
        other = str(row.get("ref") or "").upper()
        field = str(row.get("field"))
        if ts >= since and other and other != str(ref).upper() and _norm(field) not in expected.get(other, set()):
            hits.setdefault(other, set()).add(field)
    return [f"{k} changed ({', '.join(sorted(v))})" for k, v in sorted(hits.items())]


@app.post("/api/emails/{email_id}/verify")
def verify(email_id: str) -> dict[str, Any]:
    item = get_email(email_id)
    item["checks"] = verify_changes(item)
    return {"checks": item["checks"]}


@app.post("/api/emails/{email_id}/send")
def send(email_id: str, body: SendBody) -> dict[str, Any]:
    item = get_email(email_id)
    if item["state"] not in ("verified", "needs_human"):
        raise HTTPException(409, f"email is {item['state']}, cannot send yet")
    item["sent_reply"] = body.reply or (item["approved_plan"] or item["plan"] or {}).get("draft_reply")
    set_state(item, "sent")
    return public_item(item)


@app.post("/api/demo/reset")
def demo_reset() -> dict[str, Any]:
    for run in list(RUNS.values()):  # free H slots before forgetting the runs
        if run.status == "running":
            try:
                agent.cancel(run)
            except Exception:  # noqa: BLE001
                pass
    if not PMS_URL:
        pms, msg = None, "Console reset (no PMS configured)."
    elif not PMS_RESET_TOKEN:
        pms, msg = None, "Console reset. PMS NOT reset: PMS_RESET_TOKEN is not set."
    else:
        try:
            pms = httpx.post(f"{PMS_URL}/api/reset", headers={"X-Reset-Token": PMS_RESET_TOKEN},
                             timeout=60).status_code
        except Exception as exc:  # noqa: BLE001
            pms = f"error: {exc}"
        msg = ("Console and PMS reset to the demo data." if pms == 200
               else f"Console reset. PMS reset FAILED ({pms}{': wrong token' if pms == 403 else ''}).")
    reset_state()
    return {"ok": True, "pms_reset": pms, "message": msg}
