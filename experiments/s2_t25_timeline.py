"""T25: split past H sessions into queue/start time and per-step time, from their recorded events (no new H runs).
Usage: .venv\Scripts\python experiments\s2_t25_timeline.py  -> experiments/s2_t25_timeline.jsonl + table on stdout"""
import json, sys, datetime as dt
from pathlib import Path
import truststore; truststore.inject_into_ssl()
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
from hai_agents import Client

def ts(e):
    t = getattr(e, "timestamp", None) or getattr(e, "created_at", None)
    return t if isinstance(t, dt.datetime) else dt.datetime.fromisoformat(str(t).replace("Z", "+00:00"))

def events(c, sid):
    out, page = [], 1
    while True:
        p = c.sessions.list_session_events(sid, page=page, size=100, sort="timestamp")
        items = p.items or []
        out += items
        if len(items) < 100: return out
        page += 1

def timeline(c, sid):
    evs = events(c, sid)
    t0 = ts(evs[0]); rows = []; started = None; end = None
    for e in evs:
        typ = getattr(e, "type", type(e).__name__)
        t = (ts(e) - t0).total_seconds()
        d = getattr(e, "data", None)
        d = d.model_dump(exclude_none=True) if hasattr(d, "model_dump") else (d or {})
        if typ == "AgentStartedEvent" and started is None: started = t
        if typ in ("AgentCompletionEvent", "AgentErrorEvent"): end = t
        if typ == "AgentEvent" and d.get("kind") == "tool_result":
            req = d.get("tool_req") or {}
            a = req.get("args") or {}
            rows.append({"t": round(t, 1), "tool": req.get("tool_name"),
                         "arg": str(a.get("url") or a.get("element") or a.get("text") or a.get("query") or "")[:60]})
    return {"session": sid, "events": len(evs), "agent_started_s": started, "end_s": end or round((ts(evs[-1]) - t0).total_seconds(), 1),
            "types": sorted({getattr(e, "type", "") for e in evs}), "tools": rows}

if __name__ == "__main__":
    c = Client()
    runs = []
    for f in ["s2_t23_e1.jsonl", "s2_reliability_results.jsonl"]:
        for l in (ROOT / "experiments" / f).open(encoding="utf-8"):
            r = json.loads(l)
            if r["email"] != "E1": continue
            for kind in ("analyse", "apply"):
                x = r.get(kind) or {}
                if x.get("replay"):
                    runs.append((f, r["trial"], kind, x["seconds"], x["replay"].rsplit("/", 1)[-1]))
    out = (ROOT / "experiments/s2_t25_timeline.jsonl").open("w", encoding="utf-8")
    for f, n, kind, secs, sid in runs:
        try:
            tl = timeline(c, sid)
        except Exception as exc:
            print(f, n, kind, "ERR", exc); continue
        tl.update(file=f, trial=n, kind=kind, wall_s=secs)
        out.write(json.dumps(tl, default=str) + "\n")
        print(f"{f[:14]} #{n} {kind:7} wall {secs:5}s start {tl['agent_started_s']} end {tl['end_s']} | " +
              " ".join(f"{s['t']}:{s['tool']}" for s in tl["tools"]))
