"""T38: E2-E6 regression retest of the shipped console/h_agent.py (start_url, low effort on Apply,
`reason` required, empty-plan retry) against the deployed PitfieldDesk, with the T22 harness.

Adds E3, E4, E5 to s2_reliability's SEED/REF/EXPECT and a "reason filled on every change" check.
Two lanes = at most 2 H sessions at once. console/ is not edited or patched.

Usage (repo root):
    .venv/Scripts/python experiments/s2_t38.py
Results: experiments/s2_t38_results.jsonl
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_reliability as sr  # noqa: E402

sr.RESULTS = Path(__file__).with_name("s2_t38_results.jsonl")
_F = dict(early_check_in=False, late_checkout=False, cot=False, extra_bed=False)
sr.SEED.update({
    "PH-1057": dict(guest_name="Priya Patel", email="priya.patel@example.com", phone="+44 7700 900234",
                    adults=2, children=0, room_type="Family", room_no="302", arrival_date="2026-11-30",
                    departure_date="2026-12-03", eta="15:00", notes="", **_F),
    "PH-1039": dict(guest_name="Tomas Novak", email="tomas.novak@example.com", phone="+420 601 234 567",
                    adults=2, children=0, room_type="Twin", room_no="205", arrival_date="2026-11-25",
                    departure_date="2026-11-29", eta="15:00", notes="", **_F),
    "PH-1063": dict(guest_name="Giulia Rossi", email="giulia.rossi@example.com", phone="+39 347 123 4567",
                    adults=2, children=0, room_type="Double", room_no="108", arrival_date="2026-11-29",
                    departure_date="2026-12-02", eta="15:00", notes="", **_F),
})
sr.REF.update({"E3": "PH-1057", "E4": "PH-1039", "E5": "PH-1063"})
sr.EXPECT.update({
    "E3": {"needs_human": False, "after": {"children": 1, "cot": True}, "notes_has": []},
    "E4": {"needs_human": False, "after": {"departure_date": "2026-11-30"}, "notes_has": []},
    "E5": {"needs_human": False, "after": {}, "notes_has": ["nut"]},
})
_orig_score_plan, _orig_score_after = sr.score_plan, sr.score_after


def score_plan(eid, plan):
    probs = _orig_score_plan(eid, plan)
    if eid == "E5" and isinstance(plan, dict) and not plan.get("needs_human") and not plan.get("changes"):
        probs.append("no changes proposed")  # E5 expects only a Notes change, so the base check skips it
    for c in (plan or {}).get("changes") or [] if isinstance(plan, dict) else []:
        if not (c.get("reason") or "").strip():
            probs.append(f"empty reason on {c.get('field')}")
    return probs


def score_after(eid, before, after):
    probs = _orig_score_after(eid, before, after)
    # E3/E4: a Notes line alongside the field change is fine (the prompt allows a note); don't fail on it.
    return [p for p in probs if not (p.startswith("unexpected changes") and eid in ("E3", "E4")
                                     and set(eval(p.split(": ", 1)[1])) <= {"notes"})]


sr.score_plan, sr.score_after = score_plan, score_after


def main() -> None:
    print("healthz:", sr.httpx.get(f"{sr.PMS}/healthz", timeout=90).text, flush=True)
    agent = sr.HAgent()
    lanes = [["E2", "E4", "E6"], ["E3", "E5"]]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futs = [pool.submit(lambda l=l: [sr.trial(agent, e, 1) for e in l]) for l in lanes]
        recs = [r for f in futs for r in f.result()]
    print("\n=== Summary ===")
    for r in sorted(recs, key=lambda r: r["email"]):
        print(r["email"], "ok" if r["ok"] else "FAIL", r["plan_problems"], r.get("apply_problems"))


if __name__ == "__main__":
    main()
