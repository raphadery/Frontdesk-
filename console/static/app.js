// Frontdesk console front end (vanilla JS, polls the backend).
const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const STATE_LABEL = {
  new: "New", analysing: "Agent reading PMS", awaiting_approval: "Awaiting approval", applying: "Agent updating PMS",
  verifying: "Verifying", verified: "Ready to reply", sent: "Replied", needs_human: "Needs a human",
  rejected: "Rejected", error: "Error",
};

let emails = [];
let selected = null;
let runs = {};          // run_id -> run
let detailKey = "";     // re-render the detail pane only when this changes (keeps edits)

async function api(path, opts = {}) {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}

function timeOf(iso) {
  return iso ? new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "";
}

// ------------------------------------------------------------- polling
async function refresh() {
  try {
    emails = await api("/api/emails");
    const active = emails.flatMap((i) => [i.analyse_run, i.apply_run]).filter(Boolean);
    await Promise.all(active.map(async (id) => {
      if (runs[id] && runs[id].status !== "running") return;
      runs[id] = await api(`/api/runs/${id}`);
    }));
    emails = await api("/api/emails"); // states may have advanced after polling runs
  } catch (e) { console.error(e); }
  render();
}

// ------------------------------------------------------------- render
function render() {
  renderInbox();
  renderDetail();
  renderAgent();
}

function renderInbox() {
  $("#inbox").innerHTML = emails.map((i) => {
    const e = i.email;
    return `<li class="inbox-item ${e.id === selected ? "active" : ""}" data-id="${esc(e.id)}">
      <div class="row1"><span class="from">${esc(e.from_name)}</span><span class="time">${timeOf(e.received_at)}</span></div>
      <div class="subject">${esc(e.subject)}</div>
      <span class="chip ${i.state}">${STATE_LABEL[i.state] || i.state}</span>
    </li>`;
  }).join("");
  document.querySelectorAll(".inbox-item").forEach((li) => li.onclick = () => { selected = li.dataset.id; detailKey = ""; render(); });
}

function current() { return emails.find((i) => i.email.id === selected); }

function renderDetail() {
  const item = current();
  const key = item ? `${item.email.id}:${item.state}:${item.checks ? item.checks.length : "-"}` : "none";
  if (key === detailKey) return;
  detailKey = key;
  if (!item) { $("#detail").innerHTML = `<div class="empty">Select a guest email.</div>`; return; }

  const e = item.email;
  let html = `<div class="mail-head"><h3>${esc(e.subject)}</h3>
    <div class="mail-meta">${esc(e.from_name)} &lt;${esc(e.from_email)}&gt; · ${timeOf(e.received_at)}
    ${e.booking_ref ? ` · Booking <b>${esc(e.booking_ref)}</b>` : ""}</div></div>
    <div class="mail-body">${esc(e.body)}</div>`;

  const s = item.state;
  if (s === "new" || s === "rejected" || s === "error") {
    html += `<div class="actions"><button class="primary" id="btn-analyse">${s === "new" ? "Handle with agent" : "Try again"}</button></div>`;
    if (s === "error") html += `<p class="bad-text">The agent run failed. Check the run on the right, then try again.</p>`;
  } else if (s === "analysing") {
    html += `<p class="mail-meta">The agent is reading the booking in the PMS. Nothing will be changed without your approval.</p>`;
  } else if (s === "awaiting_approval") {
    html += approvalCard(item.plan);
  } else if (s === "needs_human") {
    html += humanCard(item.plan);
  } else if (s === "applying" || s === "verifying") {
    html += `<div class="card"><h4>Applying the changes you approved…</h4>
      <p class="mail-meta">The agent is editing booking ${esc(item.approved_plan?.booking_ref || "")} in the PMS. Then Frontdesk checks every change.</p></div>`;
  } else if (s === "verified") {
    html += verifiedCard(item);
  } else if (s === "sent") {
    html += `<div class="card"><h4 class="ok-text">✓ Reply sent</h4><div class="sent-box">${esc(item.sent_reply)}</div></div>`;
  }
  $("#detail").innerHTML = html;
  wireDetail(item);
}

function factsList(plan) {
  const facts = plan?.facts || [];
  return facts.length ? `<ul class="facts">${facts.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>` : "";
}

function approvalCard(plan) {
  const changes = plan?.changes || [];
  const rows = changes.map((c, i) => `<tr>
      <td><b>${esc(c.field)}</b></td>
      <td class="cur">${esc(c.current || "—")}</td>
      <td><input data-i="${i}" value="${esc(c.proposed)}"></td>
      <td class="mail-meta">${esc(c.reason || "")}</td></tr>`).join("");
  return `<div class="card approval">
    <h4>The agent proposes ${changes.length} change${changes.length === 1 ? "" : "s"} to booking ${esc(plan?.booking_ref || "?")}</h4>
    ${factsList(plan)}
    ${changes.length ? `<table class="changes"><tr><th>Field</th><th>Now</th><th>Proposed</th><th>Why</th></tr>${rows}</table>` : `<p class="mail-meta">No change needed in the PMS.</p>`}
    <label class="field-label">Draft reply to the guest</label>
    <textarea id="reply">${esc(plan?.draft_reply || "")}</textarea>
    <div class="actions">
      <button class="primary" id="btn-approve">Approve &amp; apply</button>
      <button class="danger" id="btn-reject">Reject</button>
    </div></div>`;
}

function humanCard(plan) {
  return `<div class="card human">
    <h4 class="bad-text">⚠ This needs a human decision</h4>
    <p>${esc(plan?.needs_human_reason || "")}</p>
    ${factsList(plan)}
    <p class="mail-meta">The agent made no change in the PMS.</p>
    <label class="field-label">Suggested holding reply</label>
    <textarea id="reply">${esc(plan?.draft_reply || "")}</textarea>
    <div class="actions"><button class="primary" id="btn-send">Send holding reply</button></div></div>`;
}

function verifiedCard(item) {
  const checks = item.checks || [];
  const allOk = checks.every((c) => c.ok);
  const list = checks.map((c) => `<li>${c.ok ? "✅" : "❌"} <b>${esc(c.field)}</b> = ${esc(c.expected)}
      ${c.ok ? "" : `<span class="bad-text">(PMS shows: ${esc(c.actual)})</span>`}</li>`).join("");
  return `<div class="card">
    <h4 class="${allOk ? "ok-text" : "bad-text"}">${checks.length ? (allOk ? "✓ All changes verified in the PMS" : "Some changes did not land") : "No PMS change needed"}</h4>
    ${checks.length ? `<ul class="checks">${list}</ul>` : ""}
    <label class="field-label">Reply to the guest</label>
    <textarea id="reply">${esc(item.approved_plan?.draft_reply || item.plan?.draft_reply || "")}</textarea>
    <div class="actions"><button class="ok" id="btn-send" ${allOk ? "" : "disabled"}>Send reply</button>
    ${allOk ? "" : `<button id="btn-reanalyse">Run again</button>`}</div></div>`;
}

function wireDetail(item) {
  const id = item.email.id;
  const on = (sel, fn) => { const el = $(sel); if (el) el.onclick = fn; };
  const analyse = async () => { await api(`/api/emails/${id}/analyse`, { method: "POST" }); detailKey = ""; refresh(); };
  on("#btn-analyse", analyse);
  on("#btn-reanalyse", analyse);
  on("#btn-reject", async () => { await api(`/api/emails/${id}/reject`, { method: "POST" }); detailKey = ""; refresh(); });
  on("#btn-approve", async () => {
    const plan = item.plan || {};
    const changes = (plan.changes || []).map((c, i) => ({ ...c, proposed: document.querySelector(`input[data-i="${i}"]`).value }));
    const body = { booking_ref: plan.booking_ref, changes, draft_reply: $("#reply").value };
    $("#btn-approve").disabled = true;
    await api(`/api/emails/${id}/apply`, { method: "POST", body: JSON.stringify(body) });
    detailKey = ""; refresh();
  });
  on("#btn-send", async () => {
    await api(`/api/emails/${id}/send`, { method: "POST", body: JSON.stringify({ reply: $("#reply").value }) });
    detailKey = ""; refresh();
  });
}

let agentKey = "";
function runStatus(r) {
  return r.status === "running" ? "running" : r.status === "done" ? "✓ done" : `✗ ${esc(r.error || "failed")}`;
}
function renderAgent() {
  const item = current();
  const ids = item ? [item.analyse_run, item.apply_run].filter(Boolean) : [];
  // Rebuild only when steps/screens/status change; otherwise just tick the timers (no image flicker).
  const key = (item ? item.email.id : "-") + "|" + ids.map((id) => {
    const r = runs[id];
    return r ? `${id}:${r.status}:${r.steps.length}:${r.screens || 0}` : id;
  }).join(",");
  if (key === agentKey) {
    ids.forEach((id) => {
      const r = runs[id], el = document.querySelector(`[data-run="${id}"] .run-time`);
      if (r && el) el.innerHTML = `${runStatus(r)} · ${r.elapsed_s}s`;
    });
    return;
  }
  agentKey = key;
  if (!ids.length) { $("#agent-panel").innerHTML = `<div class="empty small">No agent run for this email yet.</div>`; return; }
  $("#agent-panel").innerHTML = ids.slice().reverse().map((id) => {
    const r = runs[id];
    if (!r) return "";
    const title = r.kind === "analyse"
      ? (item.pre_analysed ? "1 · Read booking on arrival (read only)" : "1 · Read booking (read only)")
      : "2 · Apply approved changes";
    const steps = r.steps.map((s, i) => `<li class="${r.status === "running" && i === r.steps.length - 1 ? "current" : ""}">
        <span class="dot"></span><span>${esc(s.text)}</span></li>`).join("");
    const screen = r.screen ? `<a class="screen" href="${esc(r.screen)}" target="_blank" rel="noopener" title="Open full size">
        <img src="${esc(r.screen)}" alt="What the agent sees in the PMS">
        ${r.status === "running" ? `<span class="live">● LIVE</span>` : ""}</a>` :
      (r.status === "running" && r.view_url ? `<div class="screen waiting">Agent is starting its browser…</div>` : "");
    return `<div class="run" data-run="${esc(id)}">
      <div class="run-head"><span class="run-title">${title}</span><span class="run-time">${runStatus(r)} · ${r.elapsed_s}s</span></div>
      ${screen}
      <ul class="steps">${steps}</ul>
      ${r.view_url ? `<p><a href="${esc(r.view_url)}" target="_blank" rel="noopener">Full replay on H ↗</a></p>` : ""}
    </div>`;
  }).join("");
}

// ------------------------------------------------------------- boot
async function boot() {
  const cfg = await api("/api/config");
  $("#mode").textContent = cfg.agent === "h" ? "H agent · live" : "Simulated agent";
  if (cfg.pms_url) { $("#pms-link").href = cfg.pms_url; $("#pms-link").hidden = false; }
  $("#reset").onclick = async () => {
    if (!confirm("Reset the demo? Console state is cleared and the PMS data is restored.")) return;
    const btn = $("#reset"); btn.disabled = true; btn.textContent = "Resetting…";
    try {
      const r = await api("/api/demo/reset", { method: "POST" });
      runs = {}; detailKey = ""; await refresh();
      alert(r.message || "Reset done.");
    } catch (e) {
      alert("Reset failed: " + e.message);
    } finally {
      btn.disabled = false; btn.textContent = "Reset demo";
    }
  };
  await refresh();
  if (!selected && emails.length) { selected = emails[0].email.id; render(); }
  setInterval(refresh, 1500);
}
boot();
