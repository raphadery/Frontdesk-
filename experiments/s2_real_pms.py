"""T20 feasibility test: can h/web-surfer-flash edit a booking in a real, public hotel PMS?

Target: HotelDruid's public demo (https://www.hoteldruid.com, "Demo" link: a shared sandbox,
login built into the link the site itself publishes). QloApps was the first choice, but its demo now
needs an email, phone number + OTP and a captcha before an instance is created.

The agent opens a named reservation, APPENDS "Test note from Frontdesk" to its comment (keeps the
existing text) and saves. Nothing is deleted or cancelled. Afterwards code (not the agent) reads the
reservations table and checks the note is there.

Usage (from the repo root), one H session at a time:
    .venv\\Scripts\\python experiments\\s2_real_pms.py --res 2919 --surname Pacheco --run 1
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from html import unescape
from pathlib import Path
from typing import List, Optional

import truststore

truststore.inject_into_ssl()  # this network re-signs HTTPS

import httpx  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from hai_agents import Client, HaiAgentsEnvironment  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

REGION = os.getenv("HAI_REGION", "eu").lower()
ENV = HaiAgentsEnvironment.US if REGION == "us" else HaiAgentsEnvironment.EU
SITE = "platform.hcompany.ai" if REGION == "eu" else "platform.us.hcompany.ai"
AGENT = "h/web-surfer-flash"
NOTE = "Test note from Frontdesk"
RESULTS = Path(__file__).with_name("s2_real_pms_results.jsonl")

# The public demo link exactly as hoteldruid.com publishes it (shared demo account, not a secret).
DEMO = "https://www.hoteldruid.com/demo/"
DEMO_LOGIN = "nome_utente_phpr=demo_en&password_phpr=demo"
YEAR = 2026
TABLE_URL = f"{DEMO}visualizza_tabelle.php?{DEMO_LOGIN}&anno={YEAR}&tipo_tabella=prenotazioni"

if not os.getenv("HAI_API_KEY"):
    sys.exit("HAI_API_KEY is missing from .env")


class EditResult(BaseModel):
    reservation_number: str
    client_surname: str
    comment_before: Optional[str] = Field(None, description="Comment field text before your edit")
    comment_after: Optional[str] = Field(None, description="Comment field text after saving")
    saved: bool = Field(description="True if you clicked the save/modify button and the page confirmed it")
    problems: Optional[List[str]] = None


def prompt(res: str, surname: str) -> str:
    return (
        f"Open this hotel management system (HotelDruid demo, already logged in by the link): {TABLE_URL}\n"
        f"It shows the table of reservations. Find reservation number {res} (client surname {surname}) and open "
        "it to modify it (click the reservation number or the client name). "
        f'In the reservation\'s Comment field, ADD the text "{NOTE}" at the end of the existing comment '
        "(keep any existing text; if it is empty, just write the note). Change nothing else. "
        "Then click the button that saves/submits the modification, and confirm it is saved. "
        "Never delete or cancel a reservation, and do not touch any other reservation. "
        "Report the reservation number, client surname, the comment before and after, whether it was saved, "
        "and any problems."
    )


def comment_in_table(res: str) -> Optional[str]:
    """Code-side verification: read the reservation's row from the public table."""
    html = httpx.get(TABLE_URL, timeout=60, follow_redirects=True).text
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.S | re.I):
        cells = [unescape(re.sub(r"<[^>]+>", " ", c)).split() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, flags=re.S | re.I)]
        cells = [" ".join(c) for c in cells]
        if cells and cells[0] == res:
            return cells[-1]
    return None


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--res", required=True, help="reservation number, e.g. 2919")
    p.add_argument("--surname", required=True)
    p.add_argument("--run", type=int, default=1)
    a = p.parse_args()

    before = comment_in_table(a.res)
    print(f"Comment before (table): {before!r}")
    rec = {"run": a.run, "res": a.res, "surname": a.surname, "agent": AGENT,
           "started": dt.datetime.now().isoformat(timespec="seconds"), "table_before": before}
    t0 = time.monotonic()
    try:
        r = Client(environment=ENV).run_session(
            agent=AGENT, messages=prompt(a.res, a.surname), answer_schema=EditResult,
            max_time_s=420, timeout_seconds=600,
        )
        rec.update(id=r.id, status=str(r.status), outcome=r.outcome, error=r.error, error_code=r.error_code,
                   answer=r.answer.model_dump() if isinstance(r.answer, BaseModel) else r.answer,
                   schema_ok=isinstance(r.answer, BaseModel))
    except Exception as e:  # noqa: BLE001
        rec.update(exception=f"{type(e).__name__}: {e}", raw=getattr(e, "raw", None))
    rec["seconds"] = round(time.monotonic() - t0, 1)
    if rec.get("id"):
        rec["replay"] = f"https://{SITE}/agents/sessions/{rec['id']}"
    after = comment_in_table(a.res)
    rec["table_after"] = after
    rec["verified"] = bool(after and NOTE in after)
    rec["kept_old_text"] = (not before) or bool(after and before.strip() in after)
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
    print(json.dumps(rec, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
