// Live agent panel. Talks to /api/* (scripts/serve_demo.py); stays hidden in static mode.
const root = document.getElementById("agent-panel");
const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const LABEL = { planner: "Planner", buyer: "Buyer", seller: "Seller", analyst: "Analyst" };
const fmt = (n) => "$" + Number(n).toFixed(2);

const css = `
#agent-panel .log{max-height:340px;overflow:auto;border:1px solid var(--line);border-radius:8px;padding:8px 10px;background:var(--bg)}
#agent-panel .ev{margin:6px 0;font-size:14px}
#agent-panel .chip{display:inline-block;font-size:12px;font-weight:600;padding:1px 8px;border-radius:999px;margin-right:6px;border:1px solid var(--line);color:var(--ink)}
#agent-panel .chip.planner{border-color:var(--accent);color:var(--accent)}
#agent-panel .chip.buyer{border-color:var(--good);color:var(--good)}
#agent-panel .chip.seller{border-color:var(--warn);color:var(--warn)}
#agent-panel .chip.analyst{border-color:var(--dot);color:var(--dot)}
#agent-panel .tool{color:var(--mute);font-size:12px;font-family:ui-monospace,Menlo,monospace}
#agent-panel .stage{color:var(--mute);font-size:12px;text-transform:uppercase;letter-spacing:.05em;margin-top:10px}
#agent-panel .badge{display:none;border:1px solid var(--warn);color:var(--warn);border-radius:999px;padding:1px 10px;font-size:12px}
#agent-panel .deal{border:1px solid var(--good);border-radius:8px;padding:8px 10px;margin:8px 0}
#agent-panel .err{border:1px solid var(--bad);color:var(--bad);border-radius:8px;padding:6px 10px;margin:6px 0}
#agent-panel .clamp{color:var(--warn);font-size:12px}
#agent-panel pre{white-space:pre-wrap;font:inherit;margin:2px 0 0}
`;

function init(status) {
  if (!status || !status.available) return;
  document.head.insertAdjacentHTML("beforeend", `<style>${css}</style>`);
  root.innerHTML = `<section class="card"><h2>Agent team</h2>
    <div class="row"><button id="ap-run">Run demo</button><button class="ghost" id="ap-approve" disabled>Approve</button>
      <button class="ghost" id="ap-advance">Advance 2 weeks</button><button class="ghost" id="ap-reset">Reset</button>
      <span class="badge" id="ap-badge">Replaying recorded run</span></div>
    <div class="log" id="ap-log" style="margin-top:10px" aria-live="polite"></div></section>`;
  const log = $("ap-log");
  $("advance").style.display = "none";  // the panel's own Advance button drives round 2 when the agent server is running
  let es = null, poll = null, since = 0;

  const add = (html) => { const d = document.createElement("div"); d.className = "ev"; d.innerHTML = html; log.appendChild(d); log.scrollTop = log.scrollHeight; return d; };
  const esc = (s) => String(s ?? "").replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  const chip = (a) => `<span class="chip ${a}">${LABEL[a] || a}</span>`;
  const post = (p, b) => fetch(p, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b || {}) }).then((r) => r.json());

  function setControls(ev) {
    const pct = Math.min(150, Math.max(50, Math.round(ev.budget_multiplier * 10) * 10));
    $("budget").value = pct; $("budget").dispatchEvent(new Event("input"));
    if (ev.margin) { $("margin").value = ev.margin; $("margin").dispatchEvent(new Event("input")); }
    $("optimize").click();
  }

  function handle(ev) {
    if (ev.replayed) $("ap-badge").style.display = "inline-block";
    switch (ev.type) {
      case "stage": add(`<div class="stage">${esc(ev.name)}</div>`);
        if (ev.name === "planning" && $("advance").getAttribute("aria-pressed") === "true") $("advance").click();  // new run starts at round 1
        break;
      case "agent_message": { const d = add(`${chip(ev.agent)}<pre></pre>`); d.querySelector("pre").innerHTML = esc(ev.text).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>"); break; }
      case "tool_call": add(`<span class="tool">${esc(ev.agent)} → ${esc(ev.name)}(${esc(JSON.stringify(ev.args))}) ${ev.summary === "ok" ? "" : esc(ev.summary)}</span>`); break;
      case "negotiation_turn": { const d = add(`${chip(ev.speaker)}<strong>${fmt(ev.cpm)} CPM</strong> ${ev.clamped ? '<span class="clamp">(held to the agreed limits)</span>' : ""}<pre></pre>`); d.querySelector("pre").textContent = ev.message; break; }
      case "deal": add(ev.status === "deal"
        ? `<div class="deal"><strong>${esc(ev.item)}: CPM ${fmt(ev.ask)} → ${fmt(ev.cpm)}</strong> · ${ev.extra_impressions_pct}% more impressions for the same spend</div>`
        : `<div class="deal" style="border-color:var(--warn)">No deal inside the walk-away CPM (${fmt(ev.walk_away)}).</div>`); break;
      case "approval_request": add(`<strong>Waiting for you:</strong> ${esc(ev.message)}`); $("ap-approve").disabled = false; break;
      case "approved": add(`<div class="deal">${esc(ev.message)}</div>`); $("ap-approve").disabled = true; break;
      case "set_controls": setControls(ev); break;
      case "advance": if ($("advance").getAttribute("aria-pressed") !== "true") $("advance").click(); break;
      case "error": add(`<div class="err">${esc(ev.message)}</div>`); break;
    }
    if (ev.type === "approval_request" && params.get("autoapprove")) post("/api/approve").then(() => params.get("autoadvance") && post("/api/advance"));
  }

  function connect() {
    if (es) es.close();
    since = 0; log.innerHTML = ""; $("ap-badge").style.display = "none"; $("ap-approve").disabled = true;
    const take = (ev) => { if (ev.id >= since) { since = ev.id + 1; handle(ev); } };
    if (params.get("poll")) {  // polling mode (used for headless screenshots; SSE keeps the page "busy")
      if (poll) clearInterval(poll);
      poll = setInterval(() => fetch(`/api/log?since=${since}`).then((r) => r.json()).then((evs) => evs.forEach(take)), 300);
      return;
    }
    es = new EventSource(`/api/events?since=0`);
    es.onmessage = (m) => take(JSON.parse(m.data));
  }
  $("ap-run").onclick = async () => { await post("/api/reset"); connect(); await post("/api/start", { brief: $("brief").value }); };
  $("ap-approve").onclick = () => { $("ap-approve").disabled = true; post("/api/approve"); };
  $("ap-advance").onclick = () => post("/api/advance");
  $("ap-reset").onclick = async () => { await post("/api/reset"); connect(); };
  connect();
  if (params.get("autorun")) $("ap-run").click();
}

fetch("/api/status").then((r) => r.json()).then(init).catch(() => {});
