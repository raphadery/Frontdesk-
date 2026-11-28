"""T25 speed trims, tested without editing console/: runs the T22 harness (s2_reliability.trial) on E1
with console.h_agent patched in memory.

Variants:
  start_url      the H browser starts on the booking page (session override
                 agent.environments[kind=web].start_url), and both prompts say the page is already open,
                 so the agent skips its first go_to_web step.
  start_url_low  the same, plus agent.reasoning_effort = "low" (less thinking before each step).

Usage (repo root):
    .venv/Scripts/python experiments/s2_t25_trim.py --variant start_url --trials 3
Results: experiments/s2_t25_trim_<variant>.jsonl (same record format as s2_reliability_results.jsonl).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_reliability as sr  # noqa: E402  (loads .env, sets PMS_URL, imports console.h_agent)
import console.h_agent as ha  # noqa: E402

STATE: dict[str, str | None] = {"url": None}
_orig_analyse, _orig_apply = ha.analyse_prompt, ha.apply_prompt


def analyse_prompt(pms, email):
    p = _orig_analyse(pms, email)
    ref = email.get("booking_ref")
    STATE["url"] = f"{pms}/bookings/{ref}" if ref else None
    if ref:
        p = p.replace(f"Open the booking directly: {pms}/bookings/{ref}",
                      f"The browser already shows the booking page {pms}/bookings/{ref} "
                      f"(only if it does not, open that URL)")
    return p


def apply_prompt(pms, plan):
    p = _orig_apply(pms, plan)
    ref = ha.valid_ref(plan.get("booking_ref"))
    STATE["url"] = f"{pms}/bookings/{ref}"
    return p.replace(f"1. Open {pms}/bookings/{ref}",
                     f"1. The browser already shows {pms}/bookings/{ref} (only if it does not, open that URL).")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["start_url", "start_url_low"], required=True)
    ap.add_argument("--trials", type=int, default=3)
    a = ap.parse_args()
    sr.RESULTS = Path(__file__).with_name(f"s2_t25_trim_{a.variant}.jsonl")
    ha.analyse_prompt, ha.apply_prompt = analyse_prompt, apply_prompt

    agent = sr.HAgent()
    orig_start = agent.client.start_session

    def start_session(**kw):
        ov = {}
        if STATE["url"]:
            ov["agent.environments[kind=web].start_url"] = STATE["url"]
        if a.variant == "start_url_low":
            ov["agent.reasoning_effort"] = "low"
        print("  overrides:", ov, flush=True)
        return orig_start(**kw, overrides=ov or None)

    agent.client.start_session = start_session
    recs = [sr.trial(agent, "E1", n) for n in range(1, a.trials + 1)]
    print(f"\n{a.variant}: {sum(r['ok'] for r in recs)}/{len(recs)} fully ok")


if __name__ == "__main__":
    main()
