"""Real agent runs on the H Agents API (T11 Analyse, T12 Apply).

Same interface as MockAgent: start(kind, email, plan) -> Run, poll(run), cancel(run).
Each run is one H session driven from a background thread, which streams the
session's events into run.steps so the console can show them live.

Env: PMS_URL (public URL of PitfieldDesk; H agents cannot reach localhost),
     FRONTDESK_H_MODEL (default h/web-surfer-flash), HAI_API_KEY, HAI_REGION.
"""

from __future__ import annotations

import os
import re
import threading
import time
import uuid
from typing import Any, Optional

import httpx
from hai_agents import Client
from pydantic import BaseModel, ValidationError

from .agent import Run

H_MODEL = os.getenv("FRONTDESK_H_MODEL", "h/web-surfer-flash")
MAX_TIME_S = int(os.getenv("FRONTDESK_MAX_TIME_S", "300"))
HOTEL = "The Pitfield, London N1"

# Field labels the agent may use in a plan. app.verify_changes maps them to PMS JSON keys.
FIELD_LABELS = [
    "Guest name", "Email", "Phone", "Adults", "Children", "Room type", "Room no.",
    "Arrival date", "Departure date", "ETA", "Early check-in", "Late checkout",
    "Cot", "Extra bed", "Notes",
]
CHECKBOXES = {"Early check-in", "Late checkout", "Cot", "Extra bed"}


# ---------------------------------------------------------------- answer schemas
# Every list is Optional: agents return null instead of [] (lesson from T3).
class Change(BaseModel):
    field: str
    current: Optional[str] = None
    proposed: str
    reason: Optional[str]  # required but nullable: left optional, it came back empty in 4/6 T25 runs


class Plan(BaseModel):
    # Required but nullable: the model must address them (optional fields came back null in T23),
    # and a null still validates (lists must accept null: the agent returns null, not []).
    booking_ref: Optional[str]
    booking_found: bool = True  # agents sometimes leave it out (2/25 plans lost in T22)
    facts: Optional[list[str]]
    changes: Optional[list[Change]]
    draft_reply: str
    needs_human: bool
    needs_human_reason: Optional[str] = None


class ApplyResult(BaseModel):
    booking_ref: Optional[str] = None
    saved: bool
    applied: Optional[list[str]] = None
    problems: Optional[list[str]] = None


# ---------------------------------------------------------------- prompts
def analyse_prompt(pms: str, email: dict[str, Any]) -> str:
    ref = email.get("booking_ref")
    find = (f"The browser already shows the booking page {pms}/bookings/{ref} "
            f"(only if it does not, open that URL)" if ref else
            f"The guest gave no booking reference. Search for it: {pms}/bookings?q=<guest surname>, "
            f"then open the matching booking. If there is no booking, say booking_found = false.")
    return f"""You help the reception team of {HOTEL}. Their booking system is PitfieldDesk at {pms}

READ ONLY. Do not change, type into or save anything in PitfieldDesk. You only look and report.

A guest sent this email:
From: {email.get('from_name')} <{email.get('from_email')}>
Subject: {email.get('subject')}
---
{email.get('body')}
---

Steps:
1. {find}
2. Read the booking: guest, dates, room no., room type, ETA, the checkboxes and Notes.
3. Only if needed for this request:
   - early check-in or room readiness: open {pms}/rooms and read the housekeeping status and "ready at" time of the booked room.
     If the guest wants to arrive BEFORE the room is ready, propose ETA = the room's "ready at" time (not the guest's time),
     tick "Early check-in" (Yes), and add the request and any occasion to Notes (e.g. "Early check-in requested 11:00, room ready 11:30. Anniversary.").
     If the room is ready before the guest's time, propose ETA = the guest's time and tick "Early check-in".
     An early check-in request ALWAYS gives these changes (ETA, Early check-in, Notes), even if the reply already explains it:
     the reply alone does not update the booking.
   - extra night or date change: a night is named by its date, and a stay from 25 Nov to 29 Nov covers the nights of 25, 26, 27 and 28 Nov.
     So ONE MORE NIGHT at the end = the night of the CURRENT departure date. Open {pms}/availability?date=<current departure date>
     and check whether the booked room is listed as free. If it is, propose only the new Departure date. If it is not, say so in facts
     and propose no change (the receptionist decides the room move).
4. Answer with a plan.

Plan rules:
- booking_ref: ALWAYS the exact reference shown on the booking page you opened, e.g. "PH-1042". Never null when you found the booking.
- booking_found: true if you opened the guest's booking, else false.
- facts: short facts you checked, e.g. "Room 104 is Dirty, ready at 11:30". Always give at least the booking and what you checked.
- changes: the edits the receptionist should make in the booking form. Use only these field names: {", ".join(FIELD_LABELS)}.
  current = value now, proposed = new value, reason = ALWAYS one short sentence on why (e.g. "Room 104 ready at 11:30"). Checkboxes ({", ".join(sorted(CHECKBOXES))}): "Yes" or "No". ETA: HH:MM, 24h. Dates: YYYY-MM-DD.
  Notes: proposed is the complete new Notes text (keep the existing text, add the new information at the end).
  A new arrival time from the guest ALWAYS gives two changes: ETA = that time, and a Notes line with the time and the reason
  (e.g. "Late arrival ~23:30, flight delayed."). If it is after reception closes, add the key-safe arrangement to that Notes line.
  The key safe is not a reason to propose no change.
  Only propose what the guest asked for and the PMS allows. changes = null ONLY when the email asks for nothing that a
  booking field records (arrival time, dates, guests, room, checkboxes, Notes), when the room is not free for an extra night
  (step 3), or when needs_human is true. If draft_reply confirms anything (a time, a request noted, an occasion), the
  matching changes MUST be in changes: the reply must never say more than the booking will show.
- needs_human = true, with changes = null and a reason, for: refunds, payments, discounts or compensation, complaints, cancellations, legal or medical questions beyond writing a note, or anything you cannot check in PitfieldDesk.
  An allergy or dietary need is NOT needs_human: propose adding it to Notes. A special occasion (anniversary, birthday,
  honeymoon) or "make it special" is NOT needs_human and NOT compensation: put it in Notes and mention it warmly in the reply.
- draft_reply: a warm, short reply to the guest in the language of their email, signed "Reception, The Pitfield".
  Promise only what you saw in PitfieldDesk (e.g. a room ready time). For needs_human, write a polite holding reply saying the manager will reply today.
- Use plain ASCII punctuation in every text: "-" not en/em dashes, straight quotes.
"""


RETRY_NOTE = """
IMPORTANT: a previous attempt proposed NO change to the booking (changes = null). Check again.
If the guest asks for anything a booking field records (arrival time, dates, guests, a checkbox, or something for the
team to know such as an allergy, a dietary need or an occasion, which goes in Notes), changes MUST contain it.
changes = null only if nothing recordable was asked, the room is not free for an extra night, or needs_human is true.
The draft_reply must not say anything was noted or changed unless that change is in changes.
Fill EVERY field of the answer: booking_ref, facts (what you checked) and changes.
"""


def _lazy_plan(p: dict[str, Any]) -> bool:
    """No change proposed and no human needed: worth one more look (T23 empty plans; 13:30 rehearsal: E5 had facts and
    a reply saying "I have made a note", but changes = null). A legitimate no-change plan just comes back the same."""
    return not p.get("needs_human") and not p.get("changes")


def valid_ref(v: Any) -> Optional[str]:
    """A real booking reference, or None ("None"/"null"/"" from the agent count as missing)."""
    s = str(v or "").strip().upper()
    return s if re.fullmatch(r"PH-\d{3,5}", s) else None


def apply_prompt(pms: str, plan: dict[str, Any]) -> str:
    ref = valid_ref(plan.get("booking_ref"))
    if not ref:  # never let the agent pick a booking itself (T22: it edited PH-1031 instead)
        raise ValueError(f"no valid booking reference ({plan.get('booking_ref')!r})")
    lines = []
    for c in plan.get("changes") or []:
        field, value = c["field"].strip(), str(c["proposed"]).strip()
        if field in CHECKBOXES or value.lower() in ("yes", "no"):
            tick = value.lower() in ("yes", "true", "1", "on", "checked")
            lines.append(f'- "{field}" checkbox: make sure it is {"TICKED" if tick else "NOT ticked"}.')
        elif field.lower().startswith("notes"):
            lines.append(f'- "Notes": replace the whole text with exactly: {value}')
        else:
            lines.append(f'- "{field}": set it to exactly: {value}')
    return f"""You update a booking for the reception team of {HOTEL} in their booking system PitfieldDesk.
The receptionist approved these changes. Make exactly these changes and nothing else.

1. The browser already shows {pms}/bookings/{ref} (only if it does not, open that URL).
   If that page shows no booking, STOP: answer saved = false with the problem. Never search for or open another booking.
2. Make these changes:
{chr(10).join(lines)}
3. Do not change any other field. Do not open or edit any other booking. Do not press Enter in the fields.
4. When all changes are made, click "Save booking" once.
5. Check the result: a green "Booking saved" banner means success. A red "Booking NOT saved" banner lists errors: report them in problems.

Answer: saved = true only if you saw the green "Booking saved" banner. applied = the changes you made, as "Field = value".
"""


# ---------------------------------------------------------------- event -> step text
def _step_text(ev: Any) -> Optional[str]:
    """Turn one H session event into a short line for the step log, or None to skip it."""
    if getattr(ev, "type", None) != "AgentEvent":
        return None
    d = ev.data.model_dump(exclude_none=True) if hasattr(ev.data, "model_dump") else dict(ev.data or {})
    if d.get("kind") != "tool_result":
        return None
    req = d.get("tool_req") or {}
    name, args = req.get("tool_name", ""), req.get("args") or {}
    element = args.get("element")
    if name == "go_to_web":
        url = str(args.get("url", "")).split("://", 1)[-1]
        return f"Opening {url if len(url) <= 70 else url[:67] + '…'}"
    if name == "click_web":
        return f"Clicking {element}" if element else "Clicking"
    if name == "write":
        text = str(args.get("text", ""))
        text = text if len(text) < 60 else text[:57] + "…"
        return f"Typing \"{text}\"" + (f" in {element}" if element else "")
    if name == "scroll_web":
        return "Scrolling the page"
    if name == "ctrl_f_web":
        return f"Searching the page for \"{args.get('query')}\""
    if name == "press_keys_web":
        return f"Pressing {'+'.join(args.get('keys') or [])}"
    if name == "answer":
        return "Writing the answer"
    if name in ("switch_tab_web", "go_back_web", "wait_web", "wait"):
        return {"switch_tab_web": "Switching tab", "go_back_web": "Going back"}.get(name, "Waiting for the page")
    return name.replace("_web", "").replace("_", " ").capitalize() or None


def _screenshot_url(ev: Any) -> Optional[str]:
    if getattr(ev, "type", None) != "AgentEvent":
        return None
    d = ev.data.model_dump(exclude_none=True) if hasattr(ev.data, "model_dump") else dict(ev.data or {})
    if d.get("kind") == "observation_event":
        src = (d.get("image") or {}).get("source")
        if isinstance(src, str) and src.startswith("https://"):
            return src
    return None


def _answer_from(ev: Any) -> Any:
    if getattr(ev, "type", None) != "AgentEvent":
        return None
    d = ev.data.model_dump(exclude_none=True) if hasattr(ev.data, "model_dump") else dict(ev.data or {})
    if d.get("kind") == "answer_event":
        return d.get("answer")
    return None


# ---------------------------------------------------------------- agent
class HAgent:
    name = "h"

    def __init__(self) -> None:
        self.client = Client()
        self.pms = os.getenv("PMS_URL", "").rstrip("/")
        self._handles: dict[str, Any] = {}
        self._lock = threading.Lock()
        self._last_seq: dict[str, int] = {}

    def start(self, kind: str, email: dict[str, Any], plan: dict[str, Any] | None = None) -> Run:
        run = Run(id=f"h-{uuid.uuid4().hex[:8]}", kind=kind, email_id=email["id"], started=time.time())
        if not self.pms:
            run.status, run.error, run.finished = "failed", "PMS_URL is not set", time.time()
            return run
        if kind == "analyse":
            prompt, schema = analyse_prompt(self.pms, email), Plan
        else:
            try:
                prompt, schema = apply_prompt(self.pms, plan or {}), ApplyResult
            except ValueError as exc:
                run.status, run.error, run.finished = "failed", str(exc), time.time()
                return run
        # T25: open the browser straight on the booking page (E1 Apply 52/56 s -> 48-52 s)
        ref = valid_ref(email.get("booking_ref")) if kind == "analyse" else valid_ref((plan or {}).get("booking_ref"))
        start_url = f"{self.pms}/bookings/{ref}" if ref else None
        run.steps = [{"i": 0, "text": "Starting an H agent session…"}]
        threading.Thread(target=self._work, args=(run, prompt, schema), kwargs={"start_url": start_url},
                         daemon=True).start()
        return run

    def poll(self, run: Run) -> Run:  # the worker thread updates the run
        return run

    def cancel(self, run: Run) -> None:
        handle = self._handles.get(run.id)
        if handle is not None:
            try:
                handle.cancel()
            except Exception:  # noqa: BLE001
                pass
        if run.status == "running":
            run.status, run.error, run.finished = "failed", "cancelled", time.time()

    # -- worker thread
    def _add_step(self, run: Run, text: str) -> None:
        if run.steps and run.steps[-1]["text"] == text:
            return
        run.steps = run.steps + [{"i": len(run.steps), "text": text}]

    def _fetch_shot(self, run: Run, url: str, seq: int) -> None:
        """Download one screenshot (H uploads it a moment after announcing it), then publish it on the run.
        The browser only ever sees screenshots we already hold, so the live view never shows a broken image."""
        headers = {"Authorization": f"Bearer {os.getenv('HAI_API_KEY', '')}"}
        for _ in range(12):
            try:
                r = httpx.get(url, headers=headers, timeout=15, follow_redirects=True)
                if r.status_code == 200 and r.content:
                    with self._lock:
                        if seq > self._last_seq.get(run.id, 0):  # keep only newer frames
                            self._last_seq[run.id] = seq
                            run.screens = run.screens + [r.content]
                    return
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.8)

    def _finish(self, run: Run, status: str, result: Any = None, error: str | None = None) -> None:
        if run.status != "running":  # cancelled meanwhile
            return
        run.result, run.error, run.finished = result, error, time.time()
        run.status = status

    def _work(self, run: Run, prompt: str, schema: type[BaseModel], attempt: int = 1,
              start_url: str | None = None) -> None:
        overrides: dict[str, Any] = {}
        if start_url:
            overrides["agent.environments[kind=web].start_url"] = start_url
        if schema is ApplyResult:  # T25 trim 2: E1 Apply 3/3 green at low effort, ~43 s (Analyse/E6 stay default)
            overrides["agent.reasoning_effort"] = "low"
        try:
            handle = self.client.start_session(
                agent=H_MODEL, messages=prompt, answer_schema=schema,
                max_time_s=MAX_TIME_S, max_steps=40,
                overrides=overrides or None,
            )
        except Exception as exc:  # noqa: BLE001
            self._finish(run, "failed", error=f"could not start H session: {exc}")
            return
        self._handles[run.id] = handle
        run.view_url = f"https://platform.hcompany.ai/agents/sessions/{handle.id}"
        if attempt == 1:
            run.steps = [{"i": 0, "text": "Agent session started"}]
        else:
            self._add_step(run, "Second agent session started")

        idx, answer, ended, error, seq = 0, None, False, None, 0
        deadline = time.time() + MAX_TIME_S + 60
        while run.status == "running" and time.time() < deadline and not ended:
            try:
                ch = handle.changes(from_index=idx, wait_for_seconds=5)
            except Exception as exc:  # noqa: BLE001  transient network error: retry
                error = str(exc)
                time.sleep(2)
                continue
            if ch is None:  # nothing new
                continue
            events = ch.new_events or []
            idx = (ch.first_index if ch.first_index is not None else idx) + len(events)
            for ev in events:
                shot = _screenshot_url(ev)
                if shot:
                    seq += 1
                    threading.Thread(target=self._fetch_shot, args=(run, shot, seq), daemon=True).start()
                text = _step_text(ev)
                if text:
                    self._add_step(run, text)
                a = _answer_from(ev)
                if a is not None:
                    answer = a
                if getattr(ev, "type", None) in ("AgentCompletionEvent", "AgentErrorEvent", "ErrorEvent"):
                    ended = True
                    if ev.type != "AgentCompletionEvent":
                        error = str(getattr(ev, "data", "") or "agent error")[:300]
            if ch.answer is not None and answer is None:
                answer = ch.answer
            if ch.error:
                error, ended = str(ch.error), True
            if answer is not None:
                ended = True

        if run.status != "running":
            return
        if answer is None:
            self._finish(run, "failed", error=error or "the agent gave no answer in time")
        else:
            try:
                raw = answer.model_dump() if isinstance(answer, BaseModel) else answer
                if schema is Plan and isinstance(raw, dict):  # required-but-nullable: a missing key means null
                    raw = {"booking_ref": None, "facts": None, "changes": None, **raw}
                    if isinstance(raw.get("changes"), list):
                        raw["changes"] = [{"reason": None, **c} if isinstance(c, dict) else c for c in raw["changes"]]
                parsed = schema.model_validate(raw).model_dump()
                if schema is Plan and attempt == 1 and _lazy_plan(parsed):
                    # T23: the flash model sometimes fills only the required fields (facts, changes, ref all null).
                    self._end(handle)
                    self._add_step(run, "The plan proposed no change: asking the agent to check again")
                    self._work(run, prompt + RETRY_NOTE, schema, attempt=2, start_url=start_url)
                    return
                self._add_step(run, "Done")
                self._finish(run, "done", result=parsed)
            except ValidationError as exc:
                self._finish(run, "failed", error=f"answer did not match the schema: {exc.errors()[:2]}")
        self._end(handle)

    @staticmethod
    def _end(handle: Any) -> None:
        """The session idles after answering: end it so it frees one of the concurrent slots."""
        try:
            handle.cancel()
        except Exception:  # noqa: BLE001
            pass
