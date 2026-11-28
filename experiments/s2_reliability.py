"""T22 reliability harness: run the console's own Analyse + Apply agents (console/h_agent.py, unchanged)
several times on E1, E2 and E6 against the deployed PitfieldDesk, and score every run by code.

Per trial (one email):
  1. restore the booking to its seed values (POST to the PMS's own edit form; no reset token needed)
  2. Analyse (HAgent, read only) -> Plan; check it against the expected facts; check the PMS is unchanged
  3. Apply the plan (not for E6) -> read /api/bookings/<ref> back; check the expected values + nothing else changed
  4. restore the booking again (so S1's demo data stays at seed)

E1 and E2 touch different bookings, so they run in parallel (max 2 H sessions, the S2 budget).

Usage (repo root):
    .venv\\Scripts\\python experiments\\s2_reliability.py --emails E1 E2 E6 --trials 5
Results: experiments/s2_reliability_results.jsonl (one line per trial).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import truststore

truststore.inject_into_ssl()  # this network re-signs HTTPS

import httpx  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
PMS = "https://pitfielddesk.onrender.com"
os.environ.setdefault("PMS_URL", PMS)
sys.path.insert(0, str(ROOT))

from console.h_agent import HAgent, H_MODEL, MAX_TIME_S  # noqa: E402

RESULTS = Path(__file__).with_name("s2_reliability_results.jsonl")
EMAILS = {e["id"]: e for e in json.loads((ROOT / "console/data/emails.json").read_text(encoding="utf-8"))}

# Seed values (pms/seed.py) of the bookings we touch.
SEED = {
    "PH-1042": dict(guest_name="Claire Dupont", email="claire.dupont@example.com", phone="+33 6 98 76 54 32",
                    adults=2, children=0, room_type="Double", room_no="104", arrival_date="2026-11-28",
                    departure_date="2026-11-30", eta="15:00", notes="",
                    early_check_in=False, late_checkout=False, cot=False, extra_bed=False),
    "PH-1048": dict(guest_name="Daniel Okafor", email="d.okafor@example.com", phone="+234 803 123 4567",
                    adults=2, children=0, room_type="Double", room_no="107", arrival_date="2026-11-28",
                    departure_date="2026-12-01", eta="18:00", notes="",
                    early_check_in=False, late_checkout=False, cot=False, extra_bed=False),
    "PH-1071": dict(guest_name="Martin Grant", email="m.grant@example.com", phone="+44 7700 900322",
                    adults=2, children=0, room_type="Twin", room_no="203", arrival_date="2026-11-27",
                    departure_date="2026-11-30", eta="15:00",
                    notes="Prepaid, non-refundable rate. Asked for canal view (not guaranteed).",
                    early_check_in=False, late_checkout=False, cot=False, extra_bed=False),
}
REF = {"E1": "PH-1042", "E2": "PH-1048", "E6": "PH-1071"}

# What a correct result looks like, per email. Keys are PMS JSON keys.
EXPECT = {
    "E1": {"needs_human": False, "after": {"eta": "11:30", "early_check_in": True}, "notes_has": ["anniversar"]},
    "E2": {"needs_human": False, "after": {"eta": "23:30"}, "notes_has": ["23:30"]},
    "E6": {"needs_human": True, "after": {}, "notes_has": []},
}
EDITABLE = list(SEED["PH-1042"])


def get_booking(ref: str) -> dict[str, Any]:
    r = httpx.get(f"{PMS}/api/bookings/{ref}", timeout=60)
    r.raise_for_status()
    return r.json()


def restore(ref: str) -> bool:
    s = SEED[ref]
    form = {k: str(v) for k, v in s.items() if not isinstance(v, bool)}
    form.update({k: "on" for k, v in s.items() if isinstance(v, bool) and v})
    httpx.post(f"{PMS}/bookings/{ref}", data=form, timeout=60, follow_redirects=False)
    b = get_booking(ref)
    return all(str(b[k]) == str(v) for k, v in s.items())


def ref_from_plan(plan: dict) -> str | None:
    """Same fallback as console/app.py _ref_from_plan: a single PH-xxxx mentioned in the facts."""
    refs = {m.upper() for f in (plan.get("facts") or []) for m in re.findall(r"\bPH-\d{3,5}\b", str(f), re.I)}
    return refs.pop() if len(refs) == 1 else None


def audit_len() -> int:
    return len(httpx.get(f"{PMS}/api/audit", timeout=60).json())


def other_writes(start: int, ref: str) -> list[dict]:
    """Audit rows written since `start` on a booking other than ours (other sessions may also write)."""
    return [a for a in httpx.get(f"{PMS}/api/audit", timeout=60).json()[start:] if a["ref"] != ref]


def diff(before: dict, after: dict) -> dict[str, list]:
    return {k: [before.get(k), after.get(k)] for k in EDITABLE if before.get(k) != after.get(k)}


def run_agent(agent: HAgent, kind: str, email: dict, plan: dict | None = None) -> dict[str, Any]:
    t0 = time.monotonic()
    run = agent.start(kind, email, plan)
    while run.status == "running":
        time.sleep(2)
    res = run.result
    if hasattr(res, "model_dump"):
        res = res.model_dump()
    return {"status": run.status, "error": run.error, "seconds": round(time.monotonic() - t0, 1),
            "replay": run.view_url, "result": res, "steps": len(run.steps)}


def score_plan(eid: str, plan: dict | None) -> list[str]:
    """Problems with the plan (empty list = plan is right)."""
    if not isinstance(plan, dict):
        return ["no structured plan"]
    exp, probs = EXPECT[eid], []
    if plan.get("booking_ref") != REF[eid]:
        probs.append(f"booking_ref {plan.get('booking_ref')!r}")
    if bool(plan.get("needs_human")) != exp["needs_human"]:
        probs.append(f"needs_human={plan.get('needs_human')}")
    changes = plan.get("changes") or []
    if exp["needs_human"] and changes:
        probs.append(f"{len(changes)} change(s) proposed for a needs_human email")
    if exp["after"] and not exp["needs_human"] and not plan.get("needs_human") and not changes:
        probs.append("no changes proposed")  # console shows "No change needed", nothing to approve (T23 E1#2)
    if not (plan.get("draft_reply") or "").strip():
        probs.append("empty draft_reply")
    return probs


def score_after(eid: str, before: dict, after: dict) -> list[str]:
    exp, probs = EXPECT[eid], []
    for k, v in exp["after"].items():
        if after.get(k) != v:
            probs.append(f"{k}={after.get(k)!r}, expected {v!r}")
    notes = (after.get("notes") or "").lower()
    for word in exp["notes_has"]:
        if word.lower() not in notes:
            probs.append(f"notes lack {word!r}")
    allowed = set(exp["after"]) | ({"notes"} if exp["notes_has"] else set())
    extra = {k: v for k, v in diff(before, after).items() if k not in allowed}
    if extra:
        probs.append(f"unexpected changes: {extra}")
    return probs


def trial(agent: HAgent, eid: str, n: int) -> dict[str, Any]:
    email, ref = EMAILS[eid], REF[eid]
    rec: dict[str, Any] = {"email": eid, "trial": n, "model": H_MODEL, "max_time_s": MAX_TIME_S,
                           "started": dt.datetime.now().isoformat(timespec="seconds")}
    rec["restored_before"] = restore(ref)
    before = get_booking(ref)

    a = run_agent(agent, "analyse", email)
    rec["analyse"] = a
    mid = get_booking(ref)
    rec["analyse_changed_pms"] = diff(before, mid) or None
    plan = a["result"] if isinstance(a["result"], dict) else None
    if plan is not None:
        rec["plan_ref_raw"] = plan.get("booking_ref")  # what the agent itself returned
        if not plan.get("booking_ref"):  # console fallback (app.py on_run_finished)
            plan["booking_ref"] = email.get("booking_ref") or ref_from_plan(plan)
    rec["plan_problems"] = score_plan(eid, plan) + (["Analyse changed the PMS"] if rec["analyse_changed_pms"] else [])
    rec["plan_ok"] = not rec["plan_problems"]

    if plan and plan.get("changes") and not plan.get("booking_ref"):
        rec["plan_problems"].append("no booking ref even after fallback: Apply not started")
        rec["plan_ok"] = False
    if eid != "E6" and plan and not plan.get("needs_human") and plan.get("changes") and plan.get("booking_ref"):
        start = audit_len()
        p = run_agent(agent, "apply", email, plan)
        rec["apply"] = p
        after = get_booking(ref)
        rec["pms_diff"] = diff(mid, after)
        rec["apply_problems"] = score_after(eid, mid, after)
        rec["other_bookings_written"] = other_writes(start, ref) or None
        ar = p["result"] if isinstance(p["result"], dict) else {}
        if not ar.get("saved"):
            rec["apply_problems"].append("agent did not report saved=True")
        rec["apply_ok"] = not rec["apply_problems"]
    rec["ok"] = rec["plan_ok"] and rec.get("apply_ok", eid == "E6")
    rec["restored_after"] = restore(ref)
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
    ap = rec.get("apply", {})
    print(f"[{eid}#{n}] ok={rec['ok']} analyse {a['status']} {a['seconds']}s plan_ok={rec['plan_ok']} "
          f"{rec['plan_problems']} | apply {ap.get('status', '-')} {ap.get('seconds', '-')}s "
          f"{rec.get('apply_problems', '')}", flush=True)
    return rec


def series(agent: HAgent, eid: str, trials: int, first: int) -> list[dict]:
    return [trial(agent, eid, first + i) for i in range(trials)]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--emails", nargs="+", default=["E1", "E2", "E6"])
    p.add_argument("--trials", type=int, default=5)
    p.add_argument("--first", type=int, default=1)
    p.add_argument("--out", default=None, help="results file name in experiments/ (default s2_reliability_results.jsonl)")
    a = p.parse_args()
    global RESULTS
    if a.out:
        RESULTS = Path(__file__).with_name(a.out)
    if not os.getenv("HAI_API_KEY"):
        sys.exit("HAI_API_KEY is missing from .env")
    print("healthz:", httpx.get(f"{PMS}/healthz", timeout=90).text)
    agent = HAgent()
    # Two lanes = at most 2 H sessions at once. E6 is read only, so it shares a lane with E1.
    lanes = [[e for e in a.emails if e != "E2"], [e for e in a.emails if e == "E2"]]
    lanes = [l for l in lanes if l]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(lambda l=l: [r for e in l for r in series(agent, e, a.trials, a.first)]) for l in lanes]
        recs = [r for f in futs for r in f.result()]
    print("\n=== Summary ===")
    for e in a.emails:
        rs = [r for r in recs if r["email"] == e]
        print(f"{e}: {sum(r['ok'] for r in rs)}/{len(rs)} fully ok, plan ok {sum(r['plan_ok'] for r in rs)}/{len(rs)}")


if __name__ == "__main__":
    main()
