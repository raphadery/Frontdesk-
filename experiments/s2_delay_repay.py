"""T2 feasibility test: Delay Repay autopilot (idea #1).

Task A: read a real delayed London Euston train on realtimetrains.co.uk (structured answer).
Task B: open the train company's Delay Repay claim page and describe the form. Never submits.

Usage (from the repo root):
    .venv\\Scripts\\python experiments\\s2_delay_repay.py                 # A x3 and B x3, max 2 at once
    .venv\\Scripts\\python experiments\\s2_delay_repay.py --task A --runs 1
    .venv\\Scripts\\python experiments\\s2_delay_repay.py --task B --operator "Avanti West Coast"

Results are appended to experiments/s2_results.jsonl.
"""

import argparse
import datetime as dt
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, Optional

import truststore

truststore.inject_into_ssl()  # this network re-signs HTTPS

from dotenv import load_dotenv  # noqa: E402
from hai_agents import Client, HaiAgentsEnvironment  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

REGION = os.getenv("HAI_REGION", "eu").lower()
ENV = HaiAgentsEnvironment.US if REGION == "us" else HaiAgentsEnvironment.EU
SITE = "platform.hcompany.ai" if REGION == "eu" else "platform.us.hcompany.ai"
AGENT = "h/web-surfer-flash"
MAX_PARALLEL = 2  # free plan allows 3 sessions in total, shared with other Claude sessions
RESULTS = Path(__file__).with_name("s2_results.jsonl")

if not os.getenv("HAI_API_KEY"):
    sys.exit("HAI_API_KEY is missing from .env")


# ---------- Task A: real delay from Realtime Trains ----------
class TrainDelay(BaseModel):
    service_date: str = Field(description="Date of the service, YYYY-MM-DD")
    origin: str
    destination: str
    scheduled_departure: str = Field(description="HH:MM")
    train_operator: str
    scheduled_arrival: str = Field(description="HH:MM at the destination")
    actual_arrival: str = Field(description="HH:MM at the destination, as recorded")
    delay_minutes: int
    service_url: str = Field(description="URL of the service page on realtimetrains.co.uk")


def task_a_prompt() -> str:
    yesterday = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    return (
        f"Go to https://www.realtimetrains.co.uk and look at departures from London Euston (EUS) on {yesterday} "
        "between 17:00 and 21:00. Find one service that arrived at its final destination at least 15 minutes late "
        "(not cancelled). Open that service's page and read its scheduled and actual arrival time at the final "
        "destination. Report the service date, origin, destination, scheduled departure, train operator, "
        "scheduled arrival, actual arrival, delay in minutes, and the URL of the service page. "
        "Only read information; do not sign in or fill in any form."
    )


# ---------- Task B: reach the Delay Repay claim form ----------
class FormField(BaseModel):
    label: str
    field_type: str = Field(description="e.g. text, date, dropdown, file upload, checkbox")
    required: bool


class ClaimForm(BaseModel):
    train_operator: str
    claim_page_url: str = Field(description="URL of the page where the claim form starts")
    reached_form: bool = Field(description="True if the actual claim form (input fields) was visible")
    login_required: bool = Field(description="True if an account or sign-in is required before claiming")
    guest_claim_possible: bool
    ticket_upload_required: bool = Field(description="True if a ticket photo/scan upload is required")
    fields: List[FormField] = Field(description="Fields seen on the first form step(s)")
    blockers: List[str] = Field(description="CAPTCHA, cookie wall, bot detection, login wall, etc. Empty if none")
    notes: Optional[str] = None


def task_b_prompt(operator: str) -> str:
    return (
        f"Find the official Delay Repay (train delay compensation) claim page of {operator} and open it. "
        "Go as far as the claim form itself without signing in, creating an account, or entering any personal "
        "data. You may reject non-essential cookies and click 'start claim' or 'continue as guest' style buttons, "
        "but NEVER submit a form and never type into the form fields. "
        "Then report: the claim page URL, whether you reached the actual form, whether a login is required, "
        "whether a guest claim is possible, whether a ticket upload is required, the form fields you can see "
        "(label, type, required), and any blockers such as CAPTCHA or bot detection."
    )


# ---------- Runner ----------
def run_one(client: Client, task: str, run_no: int, operator: str) -> dict:
    if task == "A":
        prompt, schema = task_a_prompt(), TrainDelay
    else:
        prompt, schema = task_b_prompt(operator), ClaimForm
    rec = {"task": task, "run": run_no, "agent": AGENT, "started": dt.datetime.now().isoformat(timespec="seconds")}
    t0 = time.monotonic()
    try:
        res = client.run_session(
            agent=AGENT,
            messages=prompt,
            answer_schema=schema,
            max_time_s=420,
            timeout_seconds=600,
        )
        ans = res.answer
        rec.update(
            id=res.id,
            status=str(res.status),
            outcome=res.outcome,
            error=res.error,
            error_code=res.error_code,
            answer=ans.model_dump() if isinstance(ans, BaseModel) else ans,
            schema_ok=isinstance(ans, BaseModel),
        )
    except Exception as e:  # noqa: BLE001  (AnswerValidationError, timeouts, HTTP errors)
        rec.update(exception=f"{type(e).__name__}: {e}", raw=getattr(e, "raw", None))
    rec["seconds"] = round(time.monotonic() - t0, 1)
    if rec.get("id"):
        rec["replay"] = f"https://{SITE}/agents/sessions/{rec['id']}"
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
    print(f"[{task}#{run_no}] {rec.get('status', 'EXC')} in {rec['seconds']}s  {rec.get('replay', rec.get('exception'))}")
    return rec


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--task", choices=["A", "B", "all"], default="all")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--first", type=int, default=1, help="number of the first run (to continue a series)")
    p.add_argument("--operator", default="Avanti West Coast")
    args = p.parse_args()

    tasks = ["A", "B"] if args.task == "all" else [args.task]
    jobs = [(t, args.first + i) for t in tasks for i in range(args.runs)]
    client = Client(environment=ENV)
    with ThreadPoolExecutor(max_workers=MAX_PARALLEL) as pool:
        recs = list(pool.map(lambda j: run_one(client, j[0], j[1], args.operator), jobs))

    print("\n=== Summary ===")
    for t in tasks:
        rs = [r for r in recs if r["task"] == t]
        ok = [r for r in rs if r.get("schema_ok")]
        secs = [r["seconds"] for r in rs]
        print(f"Task {t}: {len(ok)}/{len(rs)} structured answers, avg {sum(secs) / len(secs):.0f}s")
        for r in rs:
            print(json.dumps(r.get("answer") or r.get("exception") or r.get("error"), ensure_ascii=False, default=str)[:600])


if __name__ == "__main__":
    main()
