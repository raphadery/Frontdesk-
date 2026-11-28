"""Agent runners for the Frontdesk console.

Two kinds of run (SPEC section 3):
  - "analyse": read-only session that returns a Plan
  - "apply":   session that makes exactly the approved changes in the PMS

FRONTDESK_AGENT=mock (default) simulates runs locally, no H tokens used.
FRONTDESK_AGENT=h uses the H Agents API (implemented in T11/T12).
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from .mock_data import MOCK_PLANS, generic_plan


@dataclass
class Run:
    id: str
    kind: str  # "analyse" | "apply"
    email_id: str
    started: float
    status: str = "running"  # running | done | failed
    steps: list[dict[str, Any]] = field(default_factory=list)
    result: dict[str, Any] | None = None
    error: str | None = None
    view_url: str | None = None
    finished: float | None = None
    screens: list[bytes] = field(default_factory=list)  # agent screenshots, PNG bytes (H runs only)

    def public(self) -> dict[str, Any]:
        end = self.finished or time.time()
        n = len(self.screens)
        return {
            "screen": f"/api/runs/{self.id}/screen/{n - 1}" if n else None,
            "screens": n,
            "id": self.id,
            "kind": self.kind,
            "email_id": self.email_id,
            "status": self.status,
            "steps": self.steps,
            "result": self.result,
            "error": self.error,
            "view_url": self.view_url,
            "elapsed_s": round(end - self.started, 1),
        }


class MockAgent:
    """Replays a scripted sequence of steps over a few seconds."""

    name = "mock"

    def __init__(self, step_seconds: float = 1.2):
        self.step_seconds = step_seconds
        self._scripts: dict[str, tuple[list[str], dict[str, Any]]] = {}

    def start(self, kind: str, email: dict[str, Any], plan: dict[str, Any] | None = None) -> Run:
        run = Run(id=f"mock-{uuid.uuid4().hex[:8]}", kind=kind, email_id=email["id"], started=time.time())
        ref = (plan or {}).get("booking_ref") or email.get("booking_ref") or email["from_name"]
        if kind == "analyse":
            result = MOCK_PLANS.get(email["id"]) or generic_plan(email)
            steps = [
                "Opening PitfieldDesk PMS",
                f"Searching bookings for {ref}",
                "Opening the booking detail page",
                "Reading guest details, dates, room and notes",
                "Checking the Rooms page for housekeeping status",
                "Writing the plan and the draft reply",
            ]
        else:
            changes = (plan or {}).get("changes") or []
            steps = ["Opening PitfieldDesk PMS", f"Opening booking {ref}"]
            steps += [f"Setting {c['field']} to {c['proposed']!r}" for c in changes]
            steps += ["Clicking Save booking", "Confirming the 'Booking saved' banner"]
            result = {"applied": [f"{c['field']} = {c['proposed']}" for c in changes], "problems": None}
        self._scripts[run.id] = (steps, result)
        return run

    def poll(self, run: Run) -> Run:
        if run.status != "running":
            return run
        steps, result = self._scripts[run.id]
        shown = min(len(steps), int((time.time() - run.started) / self.step_seconds) + 1)
        run.steps = [{"i": i, "text": t} for i, t in enumerate(steps[:shown])]
        if (time.time() - run.started) >= self.step_seconds * (len(steps) + 1):
            run.status, run.result, run.finished = "done", result, time.time()
        return run

    def cancel(self, run: Run) -> None:
        run.status, run.error, run.finished = "failed", "cancelled", time.time()


def make_agent(kind: str):
    if kind == "h":
        from .h_agent import HAgent  # T11

        return HAgent()
    return MockAgent()
