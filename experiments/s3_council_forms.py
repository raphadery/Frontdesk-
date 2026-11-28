"""T3 feasibility test (S3): postcode -> council -> fly-tipping / pothole report form.

One H session per postcode, run one at a time. The agent must NOT submit anything.

Usage:
    .venv\\Scripts\\python experiments\\s3_council_forms.py            # all postcodes
    .venv\\Scripts\\python experiments\\s3_council_forms.py SW7 2AZ    # a single postcode
Results are appended to experiments/s3_results.jsonl.
"""

import json
import os
import sys
import time
from pathlib import Path
from typing import List, Optional

import truststore

truststore.inject_into_ssl()  # must run before httpx / hai_agents are imported

from dotenv import load_dotenv  # noqa: E402
from hai_agents import Client, HaiAgentsEnvironment  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

REGION = os.getenv("HAI_REGION", "eu").lower()
ENV = HaiAgentsEnvironment.US if REGION == "us" else HaiAgentsEnvironment.EU
SITE = "platform.hcompany.ai" if REGION == "eu" else "platform.us.hcompany.ai"
AGENT = os.getenv("S3_AGENT", "h/web-surfer-flash")
OUT = ROOT / "experiments" / "s3_results.jsonl"

POSTCODES = ["SW7 2AZ", "E1 6AN", "N1 9GU"]  # Imperial (RBKC), Tower Hamlets, Islington


class FormField(BaseModel):
    label: str
    field_type: str = Field(description="text, textarea, select, radio, checkbox, map, file upload, date, ...")
    required: Optional[bool] = None


class CouncilForm(BaseModel):
    postcode: str
    council_name: str = Field(description="Council responsible for this postcode, as shown on gov.uk")
    council_website: Optional[str] = None
    report_type: str = Field(description="'fly-tipping' or 'pothole'")
    report_page_url: Optional[str] = Field(description="URL of the report form page actually reached")
    reached_form: bool = Field(description="True if the actual input form (not just an info page) was visible")
    account_required: Optional[bool] = Field(description="True if login/registration is required to report")
    guest_option: Optional[bool] = Field(None, description="True if you can report without an account")
    third_party_platform: Optional[str] = Field(None, description="e.g. FixMyStreet, Love Clean Streets, if used")
    # Optional: the agent sends null instead of [] when empty (which broke the first 2 runs).
    form_fields: Optional[List[FormField]] = Field(None, description="Fields on the first page(s) of the form")
    blockers: Optional[List[str]] = Field(None, description="CAPTCHA, cookie walls, login, errors...")
    notes: Optional[str] = None


TASK = """Postcode: {pc}

1. Go to https://www.gov.uk/find-local-council and enter the postcode {pc} to find the responsible local council (for London, the borough council).
2. Follow the link to that council's website and find its page to report fly-tipping (if you cannot find it, report a pothole instead).
3. Open the online report form itself. Go through the first steps only as far as needed to see the input fields (you may type the postcode {pc} into a location search, but do NOT enter any personal details).
4. List the form fields you see, and say whether an account / login is required or whether you can report as a guest.

STRICT RULE: do NOT submit, send or confirm anything. Do not create an account. Stop before any final submit button.
Decline non-essential cookies if a cookie banner appears.
"""


def run_one(client: Client, pc: str) -> dict:
    t0 = time.time()
    rec = {"postcode": pc, "agent": AGENT}
    try:
        res = client.run_session(
            agent=AGENT,
            messages=TASK.format(pc=pc),
            answer_schema=CouncilForm,
            max_time_s=600,
            timeout_seconds=720,
        )
        rec.update(
            session_id=res.id,
            replay=f"https://{SITE}/agents/sessions/{res.id}",
            status=str(res.status),
            outcome=res.outcome,
            error=res.error,
            error_code=res.error_code,
            answer=res.answer.model_dump() if isinstance(res.answer, BaseModel) else res.answer,
        )
    except Exception as e:  # keep going with the next postcode
        rec.update(status="exception", error=f"{type(e).__name__}: {e}")
    rec["seconds"] = round(time.time() - t0, 1)
    return rec


def main() -> None:
    if not os.getenv("HAI_API_KEY"):
        sys.exit("HAI_API_KEY is missing in .env")
    pcs = [" ".join(sys.argv[1:]).upper()] if len(sys.argv) > 1 else POSTCODES
    client = Client(environment=ENV)
    for pc in pcs:  # sequential: max 1 H session at a time
        print(f"\n=== {pc} ({AGENT}) ===", flush=True)
        rec = run_one(client, pc)
        print(json.dumps(rec, indent=2, ensure_ascii=False, default=str), flush=True)
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")


if __name__ == "__main__":
    main()
