"""Inspect an H agent session: status, answer, live-view link, recent events.

Usage: .venv\\Scripts\\python inspect_session.py <session_id> [--cancel]
"""

import json
import os
import sys

import truststore

truststore.inject_into_ssl()

import httpx  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

load_dotenv(".env")
REGION = os.getenv("HAI_REGION", "us").lower()
API = ("https://agp.hcompany.ai" if REGION == "us" else "https://agp.eu.hcompany.ai") + "/api/v2"
H = {"Authorization": f"Bearer {os.environ['HAI_API_KEY']}"}
sid = sys.argv[1]

s = httpx.get(f"{API}/sessions/{sid}", headers=H, timeout=30).json()
for k in ("status", "error_code", "error", "latest_answer", "agent_view_url", "created_at"):
    if s.get(k) is not None:
        print(f"{k}: {s[k]}")
print("keys:", sorted(s.keys()))

c = httpx.get(f"{API}/sessions/{sid}/changes", params={"from_index": 0, "wait_for_seconds": 0}, headers=H, timeout=30)
print("changes HTTP", c.status_code)
if c.status_code == 200:
    d = c.json()
    ev = d.get("events") or []
    print("changes keys:", sorted(d.keys()), "| events:", len(ev))
    for e in ev[-15:]:
        print("-", json.dumps(e, ensure_ascii=False)[:300])

if "--cancel" in sys.argv:
    r = httpx.delete(f"{API}/sessions/{sid}", headers=H, timeout=30)
    print("cancel HTTP", r.status_code)
