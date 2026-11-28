"""First-agent smoke test for the H Company Agents API.

Usage:
    .venv\\Scripts\\python smoke_test.py               # key check + one short web task
    .venv\\Scripts\\python smoke_test.py --check-only  # key check only (no session, no tokens)
"""

import os
import sys

import truststore

truststore.inject_into_ssl()  # use the OS certificate store (works behind TLS-inspecting networks)

import httpx  # noqa: E402
from dotenv import load_dotenv
from hai_agents import Client, HaiAgentsEnvironment

load_dotenv()

REGION = os.getenv("HAI_REGION", "eu").lower()
ENV = HaiAgentsEnvironment.US if REGION == "us" else HaiAgentsEnvironment.EU
API = f"{ENV.value}/api/v2"
KEY = os.getenv("HAI_API_KEY")

if not KEY:
    sys.exit("HAI_API_KEY is missing. Copy .env.example to .env and paste your key.")

# 1. Key + region check (cheap, no session started).
r = httpx.get(f"{API}/sessions/quota", headers={"Authorization": f"Bearer {KEY}"}, timeout=20)
print(f"[{REGION.upper()}] quota check -> HTTP {r.status_code}")
if r.status_code == 401:
    other = "eu" if REGION == "us" else "us"
    sys.exit(f"Key rejected. If you signed up on the other platform, set HAI_REGION={other} in .env.")
r.raise_for_status()
print(r.json())

if "--check-only" in sys.argv:
    sys.exit(0)

# 2. One short real task in a cloud browser.
client = Client(environment=ENV)
result = client.run_session(
    agent="h/web-surfer-flash",
    messages="Go to news.ycombinator.com and return the title of the current top story.",
    timeout_seconds=300,
)
print("status:", result.status)
print("answer:", result.answer)
sid = getattr(result, "id", None) or getattr(result, "session_id", None)
if sid:
    site = "platform.hcompany.ai" if REGION == "eu" else "platform.us.hcompany.ai"
    print("session id:", sid)
    print("watch/replay:", f"https://{site}/agents/sessions/{sid}")
