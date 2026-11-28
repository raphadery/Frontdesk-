"""T39: our own Apply step (console wording, start_url, low reasoning effort) on HotelDruid, a real PMS we didn't build.

Same setup as T20 (HotelDruid public demo, shared demo account from the link the site publishes,
h/web-surfer-flash). The H browser starts on the reservation's modify page. The agent APPENDS
NOTE to the Comment (keeps the old text), clicks "Modify reservation" once, and reports.
Code (not the agent) reads the Comment from the public reservations table before and after,
and the step times come from the H session events (for cutting the video clip).

Usage (repo root), one H session at a time, 2 runs max:
    .venv/Scripts/python experiments/s2_t39.py --res 2185 --surname Puri --run 1
"""

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_real_pms as rp  # noqa: E402  (truststore, .env, TABLE_URL, comment_in_table)
from s2_t25_timeline import timeline  # noqa: E402
from hai_agents import Client  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

NOTE = "Early check-in 11:30. Anniversary."
RESULTS = Path(__file__).with_name("s2_t39_results.jsonl")


def page_url(res: str) -> str:
    return f"{rp.DEMO}modifica_prenota.php?id_prenota={res}&anno={rp.YEAR}&{rp.DEMO_LOGIN}"


class ApplyResult(BaseModel):
    saved: bool = Field(description="True only if you clicked the modify/save button and the page confirmed the change")
    applied: List[str] = Field(default_factory=list, description='Changes you made, as "Field = value"')
    problems: Optional[List[str]] = None


def apply_prompt(res: str, surname: str) -> str:
    # The console's Apply wording (console/h_agent.py apply_prompt), adapted to HotelDruid's screens.
    return f"""You update a booking for the reception team of a hotel in their booking system HotelDruid.
The receptionist approved these changes. Make exactly these changes and nothing else.

1. The browser already shows the page "Modify or delete reservation {res}" (client {surname}).
   Only if it does not, open: {page_url(res)}
   If that page shows no reservation {res}, STOP: answer saved = false with the problem. Never search for or open another reservation.
2. Make this change:
- "Comment": keep the existing comment and add at the end: {NOTE}
  (Click the "change to" box next to Comment: it fills in the existing comment. Then type a space and the new text at the end.)
3. Do not change any other field. Do not open or edit any other reservation. Never delete or cancel anything. Do not press Enter.
4. When the change is made, click the "Modify reservation {res}" button once. If HotelDruid then asks you to confirm the modification, confirm it.
5. Check the result: HotelDruid shows a message that the reservation was modified. If it shows an error, report it in problems.

Answer: saved = true only if HotelDruid confirmed the modification. applied = the changes you made, as "Field = value".
"""


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--res", required=True)
    p.add_argument("--surname", required=True)
    p.add_argument("--run", type=int, default=1)
    a = p.parse_args()

    before = rp.comment_in_table(a.res)
    print(f"Comment before (table): {before!r}", flush=True)
    rec = {"run": a.run, "res": a.res, "surname": a.surname, "agent": rp.AGENT, "note": NOTE,
           "start_url": page_url(a.res), "overrides": ["start_url", "reasoning_effort=low"],
           "started": dt.datetime.now().isoformat(timespec="seconds"), "table_before": before}
    client = Client(environment=rp.ENV)
    t0 = time.monotonic()
    try:
        r = client.run_session(
            agent=rp.AGENT, messages=apply_prompt(a.res, a.surname), answer_schema=ApplyResult,
            max_time_s=300, timeout_seconds=420,
            overrides={"agent.environments[kind=web].start_url": page_url(a.res), "agent.reasoning_effort": "low"},
        )
        rec.update(id=r.id, status=str(r.status), outcome=r.outcome, error=r.error, error_code=r.error_code,
                   answer=r.answer.model_dump() if isinstance(r.answer, BaseModel) else r.answer)
    except Exception as e:  # noqa: BLE001
        rec.update(exception=f"{type(e).__name__}: {e}")
    rec["seconds"] = round(time.monotonic() - t0, 1)
    if rec.get("id"):
        rec["replay"] = f"https://{rp.SITE}/agents/sessions/{rec['id']}"
        try:
            rec["timeline"] = timeline(client, rec["id"])
        except Exception as e:  # noqa: BLE001
            rec["timeline_error"] = str(e)
    after = rp.comment_in_table(a.res)
    rec["table_after"] = after
    rec["verified"] = bool(after and NOTE in after)
    rec["kept_old_text"] = (not before) or bool(after and before.strip() in after)
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
    print(json.dumps(rec, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
