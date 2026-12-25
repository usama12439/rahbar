/* TijarahOS ERP, Al Majeed Traders edition: single-page app on top of /api/books. */
(() => {
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = n => (n == null || isNaN(n)) ? "–" : Math.round(n).toLocaleString("en-US");
const rs = n => "Rs " + fmt(n);
const dmy = iso => iso ? iso.slice(0, 10).split("-").reverse().join("/") + (iso.length > 10 ? " " + iso.slice(11, 16) : "") : "";
const isoDate = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const isoToday = () => isoDate(new Date());
const view = $("#view");
const S = { meta: null, branch: "", route: "dashboard" };

async function api(path, opts = {}) {
  const r = await fetch("/api/books" + path, { headers: { "Content-Type": "application/json", "X-User": "owner" }, ...opts });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail || "Something went wrong.");
  return data;
}
const post = (p, body) => api(p, { method: "POST", body: JSON.stringify(body || {}) });

function toast(msg, err) {
  const t = document.createElement("div");
  t.className = "toast" + (err ? " err" : ""); t.textContent = msg; t.setAttribute("role", "status");
  document.body.append(t); setTimeout(() => t.remove(), err ? 5200 : 3600);
}
const bname = id => (S.meta.branches.find(b => b.id === id) || {}).name_en || id;
const branchOpts = (sel, withAll, shopsOnly) =>
  (withAll ? `<option value="">All branches</option>` : "") +
  S.meta.branches.filter(b => !shopsOnly || !b.is_head).map(b => `<option value="${b.id}" ${b.id === sel ? "selected" : ""}>${esc(b.name_en)}</option>`).join("");

/* ---------------------------------------------------------------- icons */
const I = {
  dash: '<path d="M3 13h8V3H3zm10 8h8V11h-8zM3 21h8v-6H3zm10-18v6h8V3z"/>',
  ai: '<path d="M12 2l2.4 5.6L20 10l-5.6 2.4L12 18l-2.4-5.6L4 10l5.6-2.4z"/><path d="M19 15l1 2.5 2.5 1-2.5 1L19 22l-1-2.5-2.5-1 2.5-1z"/>',
  chat: '<path d="M4 4h16v12H8l-4 4z"/>',
  shield: '<path d="M12 2l8 4v6c0 5-3.5 8.5-8 10-4.5-1.5-8-5-8-10V6z"/>',
  sale: '<path d="M3 3h18l-2 10H6zM6 13l-1 5h14M9 21a1 1 0 100-2 1 1 0 000 2zm8 0a1 1 0 100-2 1 1 0 000 2z"/>',
  list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h1M3 12h1M3 18h1"/>',
  user: '<path d="M12 12a4 4 0 100-8 4 4 0 000 8zm-8 9c0-4 4-6 8-6s8 2 8 6"/>',
  buy: '<path d="M4 7h16l-1 13H5zM8 7a4 4 0 018 0"/>',
  move: '<path d="M4 8h13l-3-3M20 16H7l3 3"/>',
  box: '<path d="M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10"/>',
  tag: '<path d="M3 12V3h9l9 9-9 9z"/><circle cx="7.5" cy="7.5" r="1.5"/>',
  cash: '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="3"/>',
  exp: '<path d="M6 2h9l5 5v15H6zM14 2v6h6M9 13h6M9 17h6"/>',
  book: '<path d="M4 4h12a4 4 0 014 4v12H8a4 4 0 01-4-4z"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  log: '<path d="M12 8v5l3 2M12 22a10 10 0 110-20 10 10 0 010 20z"/>',
  spark: '<path d="M4 4h16v12H9l-5 4zM9 9h6M9 12h4"/>',
  bolt: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
  mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0014 0M12 18v4"/>',
};
const svg = k => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${I[k]}</svg>`;

const NAV = [
  [null, [["dashboard", "Dashboard", "dash"], ["ask", "Ask your books", "spark"], ["smart", "Smart actions", "bolt"]]],
  ["Rahbar AI agent", [["inbox", "AI inbox", "ai", "ai"], ["conversations", "Conversations", "chat", "ai"], ["agent", "Agent rights", "shield", "ai"]]],
  ["Sales", [["sale", "Sales invoice", "sale"], ["sales", "Sales vouchers", "list"], ["customers", "Customer ledger", "user"]]],
  ["Purchase", [["purchase", "Purchase invoice", "buy"], ["suppliers", "Supplier ledger", "user"]]],
  ["Inventory", [["transfer", "Stock transfer", "move"], ["stock", "Stock report", "box"], ["items", "Items and rates", "tag"]]],
  ["Financial", [["payment", "Cash and bank", "cash"], ["expense", "Expense", "exp"], ["cashbook", "Cash book", "book"], ["profit", "Profit and loss", "chart"]]],
  ["Admin", [["users", "Users and rights", "user"], ["userlog", "User log", "log"]]],
];

function renderNav(badge) {
  $("#nav").innerHTML = NAV.map(([g, items]) => (g ? `<div class="grp">${g}</div>` : "") + items.map(([id, label, ic, cls]) =>
    `<button data-go="${id}" class="${cls || ""} ${S.route === id ? "on" : ""}" ${S.route === id ? 'aria-current="page"' : ""}>${svg(ic)}<span>${label}</span>${id === "inbox" && badge ? `<span class="badge">${badge}</span>` : ""}</button>`).join("")).join("");
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-go]");
  if (b) { e.preventDefault(); go(b.dataset.go); }
});
async function refreshBadge() {
  try { const s = (await api("/inbox")).summary; S.badge = s.orders + s.transfers; renderNav(S.badge); } catch {}
}
window.addEventListener("hashchange", () => { const r = location.hash.slice(1); if (r && r !== S.route && VIEWS[r]) go(r); });
function go(route) {
  const side = $(".side"); if (side) { side.classList.remove("open"); const mb = $("#menu"); if (mb) { mb.setAttribute("aria-expanded", "false"); mb.textContent = "Menu"; } }
  S.route = route; if (location.hash.slice(1) !== route) history.replaceState(null, "", "#" + route); renderNav(S.badge);
  (VIEWS[route] || VIEWS.dashboard)().catch(err => { view.innerHTML = `<div class="empty">${esc(err.message)}</div>`; });
  view.focus({ preventScroll: true }); window.scrollTo(0, 0);
}
const head = (t, p, right = "") => `<div class="view-head"><div><h1>${t}</h1>${p ? `<p>${p}</p>` : ""}</div><div class="toolbar">${right}</div></div>`;

/* ---------------------------------------------------------------- dashboard */
function bars(days) {
  const map = Object.fromEntries(days.map(d => [d.date, d.v]));
  const out = []; const t = new Date();
  for (let i = 29; i >= 0; i--) { const d = isoDate(new Date(t - i * 864e5)); out.push([d, map[d] || 0]); }
  const max = Math.max(...out.map(x => x[1]), 1), W = 600, H = 170, bw = W / 30;
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Sales per day, last 30 days">` +
    out.map(([d, v], i) => { const h = Math.max(v ? 3 : 0, (H - 22) * v / max); return `<rect class="${i === 29 ? "today" : ""}" x="${i * bw + 2}" y="${H - 18 - h}" width="${bw - 4}" height="${h}" rx="2"><title>${dmy(d)}: ${rs(v)}</title></rect>`; }).join("") +
    `<text x="2" y="${H - 4}">${dmy(out[0][0]).slice(0, 5)}</text><text x="${W - 2}" y="${H - 4}" text-anchor="end">Today</text></svg>`;
}
const VIEWS = {};
VIEWS.dashboard = async () => {
  const [d, b] = await Promise.all([api("/dashboard" + (S.branch ? `?branch=${S.branch}` : "")), briefPanel().catch(() => null)]);
  const T = d.total, m = d.month;
  view.innerHTML = head("Dashboard", "Your position = receivable + stock + cash + banks − payable. Every figure comes from posted vouchers, for the head office and each shop.") + `
  <div class="kpis">
    <div class="kpi hero"><span>Your position</span><b>${rs(T.position)}</b><small>${S.branch ? esc(bname(S.branch)) : "Whole group"}</small></div>
    <div class="kpi"><span>Receivable</span><b>${rs(T.receivable)}</b><small>Udhar to collect</small></div>
    <div class="kpi"><span>Stock</span><b>${rs(T.stock)}</b><small>At average cost</small></div>
    <div class="kpi"><span>Cash + banks</span><b>${rs(T.cash + T.banks)}</b><small>Cash ${fmt(T.cash)}</small></div>
    <div class="kpi bad"><span>Payable</span><b>${rs(T.payable)}</b><small>Suppliers${S.branch && S.branch !== "amt" ? " + head office" : ""}</small></div>
    <div class="kpi good"><span>Net profit, this month</span><b>${rs(m.net)}</b><small>Margin ${m.margin}%</small></div>
  </div>
  ${b ? b.html : ""}
  <div class="panel"><div class="panel-head"><h2>Your position by branch</h2><p>Money shops owe the head office cancels out in the group total.</p></div>
    <div class="tbl-wrap"><table><thead><tr><th>Branch</th><th class="n">Receivable</th><th class="n">Stock</th><th class="n">Cash</th><th class="n">Banks</th><th class="n">Payable</th><th class="n">Position</th></tr></thead>
    <tbody>${d.branches.map(b => `<tr class="click" data-branch="${b.branch_id}"><td><b>${esc(b.branch)}</b>${b.branch_id === "amt" ? '<span class="sub">Head office and warehouse</span>' : ""}</td>
      <td class="n">${fmt(b.receivable)}</td><td class="n">${fmt(b.stock)}</td><td class="n">${fmt(b.cash)}</td><td class="n">${fmt(b.banks)}</td><td class="n neg">${fmt(b.payable)}</td><td class="n"><b>${fmt(b.position)}</b></td></tr>`).join("")}</tbody>
    ${d.branches.length > 1 ? `<tfoot><tr><td>Group</td><td class="n">${fmt(T.receivable)}</td><td class="n">${fmt(T.stock)}</td><td class="n">${fmt(T.cash)}</td><td class="n">${fmt(T.banks)}</td><td class="n">${fmt(T.payable)}</td><td class="n">${fmt(T.position)}</td></tr></tfoot>` : ""}</table></div></div>
  <div class="grid3">
    <div class="panel"><div class="panel-head"><h2>Sales, last 30 days</h2><p class="num">Today ${rs(d.today.v)} · ${d.today.n} invoices</p></div>${bars(d.sales_days)}
      <div class="row4 summary" style="display:grid"><div style="display:grid"><span class="muted">Sales this month</span><b>${rs(m.sales)}</b></div><div style="display:grid"><span class="muted">Gross profit</span><b>${rs(m.gross)}</b></div><div style="display:grid"><span class="muted">Expenses</span><b>${rs(m.expense_total)}</b></div><div style="display:grid"><span class="muted">Net</span><b class="pos">${rs(m.net)}</b></div></div></div>
    <div class="panel ai"><div class="panel-head"><h2>From Rahbar</h2><span class="pill ai">AI agent</span></div>
      <div class="summary"><div><span>Orders waiting</span><b>${d.ai.orders}</b></div><div><span>Transfer requests</span><b>${d.ai.transfers}</b></div><div><span>Open tasks</span><b>${d.ai.tasks}</b></div><div><span>Sales posted from chats</span><b>${d.ai.sales_from_ai} · ${rs(d.ai.sales_from_ai_value)}</b></div></div>
      <button class="btn ai" data-go="inbox">Open AI inbox</button>
      <p class="muted" style="font-size:12.5px">Rahbar answers customers from these books. It can only request; staff approve.</p></div>
  </div>
  <div class="panel"><div class="panel-head"><h2>Low stock</h2><p>${d.low_count} items are below their reorder level (about two months of sales).</p></div>
    ${d.low_stock.length ? `<div class="tbl-wrap"><table><thead><tr><th>Item</th><th class="n">In stock</th><th class="n">Reorder level</th></tr></thead><tbody>${d.low_stock.map(i => `<tr><td>${esc(i.name)}</td><td class="n neg">${i.total}</td><td class="n">${i.reorder}</td></tr>`).join("")}</tbody></table></div>` : '<div class="empty">Nothing is below its reorder level.</div>'}</div>`;
  view.querySelectorAll("[data-branch]").forEach(r => r.onclick = () => { S.branch = r.dataset.branch; $("#scope").value = S.branch; go("dashboard"); });
  wireFlags(view);
};

/* ---------------------------------------------------------------- AI inbox */
const reqIcon = t => svg(t === "SO" ? "sale" : "move");
function reqRow(v) {
  const l = v.lines[0] || {};
  const so = v.vtype === "SO";
  const accts = S.meta.accounts.filter(a => a.branch_id === v.branch_id);
  const custs = S.meta.parties.filter(p => p.branch_id === v.branch_id && p.kind === "customer");
  return `<div class="req" data-id="${v.id}"><div class="ic">${reqIcon(v.vtype)}</div>
    <div><div><span class="code ai">${v.code}</span> <b>${so ? "Sale order" : "Stock transfer"}: ${l.qty} × ${esc(l.name)}</b></div>
      <div class="meta">${so ? `${esc(v.branch)} · ${rs(v.amount)} at ERP rates` : `${esc(v.branch)} → ${esc(v.to_branch)}`} · requested by Rahbar ${dmy(v.created_at)}</div></div>
    <div class="acts">${so ? `<select aria-label="Payment for ${v.code}" data-pay>${accts.map(a => `<option value="acct:${a.id}">${esc(a.name)}</option>`).join("")}${custs.map(c => `<option value="cust:${c.id}">Udhar · ${esc(c.name)}</option>`).join("")}</select>
      <button class="btn good sm" data-approve>Post sales invoice</button>` : `<button class="btn good sm" data-approve>Approve transfer</button>`}
      <button class="btn danger sm" data-reject>Reject</button></div></div>`;
}
VIEWS.inbox = async () => {
  const d = await api("/inbox");
  const open = d.tasks.filter(t => t.status === "open" && !t.voucher_id);
  view.innerHTML = head("AI inbox", "Everything Rahbar asked for while talking to customers. Nothing changes the books until you approve it here.",
    `<span class="pill ai">${d.requests.length} waiting</span>`) + `
  <div class="panel ai"><div class="panel-head"><h2>Requests waiting for approval</h2><p>Orders become sales invoices. Transfers move stock between branches.</p></div>
    <div style="display:grid;gap:10px" id="reqs">${d.requests.length ? d.requests.map(reqRow).join("") : '<div class="empty">No requests waiting. Try the customer chat: ask for a size, then say "I\'ll take 4".</div>'}</div></div>
  <div class="grid2">
    <div class="panel"><div class="panel-head"><h2>Tasks for staff</h2><p>Hand-offs Rahbar made instead of guessing.</p></div>
      ${open.length ? `<div class="tbl-wrap"><table><thead><tr><th>Task</th><th>What</th><th></th></tr></thead><tbody>${open.map(t => `<tr><td><span class="code">${t.id}</span><span class="sub">${dmy(t.created)}</span></td><td>${esc(t.title)}<span class="sub">${esc(t.detail)}</span></td><td class="n"><button class="btn ghost sm" data-close="${t.id}">Mark done</button></td></tr>`).join("")}</tbody></table></div>` : '<div class="empty">No open tasks.</div>'}</div>
    <div class="panel"><div class="panel-head"><h2>Asked for, not in stock</h2><p>Sizes customers wanted that no branch had. Use it to plan purchases.</p></div>
      ${d.demand.filter(x => !x.in_stock).length ? `<table><thead><tr><th>Size</th><th class="n">Times asked</th><th></th></tr></thead><tbody>${d.demand.filter(x => !x.in_stock).map(x => `<tr><td class="num">${esc(x.query_key)}</td><td class="n">${x.asks}</td><td class="n"><button class="btn ghost sm" data-go="purchase">Buy stock</button></td></tr>`).join("")}</tbody></table>` : '<div class="empty">No missed sales yet.</div>'}</div>
  </div>
  <div class="panel"><div class="panel-head"><h2>Recently handled</h2></div>
    ${d.handled.length ? `<table><thead><tr><th>Request</th><th>Item</th><th>Result</th></tr></thead><tbody>${d.handled.map(v => `<tr><td><span class="code ai">${v.code}</span></td><td>${v.lines[0] ? v.lines[0].qty + " × " + esc(v.lines[0].name) : ""}</td><td>${v.status === "approved" ? `<span class="pill good">Posted as ${esc(v.ref)}</span>` : '<span class="pill bad">Rejected</span>'}</td></tr>`).join("")}</tbody></table>` : '<div class="empty">Nothing handled yet.</div>'}</div>`;
  view.querySelectorAll(".req").forEach(row => {
    const id = row.dataset.id;
    row.querySelector("[data-approve]").onclick = async e => {
      e.target.disabled = true;
      const sel = row.querySelector("[data-pay]"); const body = {};
      if (sel) { const [k, v] = sel.value.split(":"); if (k === "acct") body.account_id = v; else { body.party_id = +v; body.paid = 0; } }
      try { const r = await post(`/inbox/${id}/approve`, body); toast(`Posted ${r.code}. Stock and books are updated.`); refreshBadge(); VIEWS.inbox(); }
      catch (err) { toast(err.message, true); e.target.disabled = false; }
    };
    row.querySelector("[data-reject]").onclick = async () => {
      try { await post(`/inbox/${id}/reject`, { reason: "Not approved by staff" }); toast("Request rejected."); refreshBadge(); VIEWS.inbox(); } catch (err) { toast(err.message, true); }
    };
  });
  view.querySelectorAll("[data-close]").forEach(b => b.onclick = async () => { await post(`/tasks/${b.dataset.close}/close`); VIEWS.inbox(); });
};

VIEWS.conversations = async () => {
  const d = await api("/inbox");
  const lang = { en: "English", ur: "Urdu", "ur-roman": "Roman Urdu", ar: "Arabic" };
  view.innerHTML = head("Conversations", "What customers asked Rahbar, with personal details removed before saving. Use it to see what people want.") + `
  <div class="panel">${d.conversations.length ? d.conversations.map(c => `<div class="chatline"><div class="muted num">${esc(c.time.slice(11))}<span class="sub">${lang[c.language] || c.language}</span></div>
    <div class="q">${esc(c.user)}<span class="sub">${c.tools.map(t => `<span class="pill muted">${esc(t)}</span>`).join(" ")}</span></div><div>${c.handoff ? '<span class="pill ai">Request made</span>' : ""}</div></div>`).join("") : '<div class="empty">No conversations yet. Open the customer chat to start one.</div>'}</div>`;
};

VIEWS.agent = async () => {
  const [u, log] = await Promise.all([api("/users"), api("/userlog?user=rahbar&limit=30")]);
  const me = u.users.find(x => x.is_agent);
  const can = { read_items: ["Read items and specs", "Brands, sizes, tread life, warranty"], read_stock: ["Read live stock", "Per branch, from posted vouchers"],
    read_rates: ["Read sale rates", "Only the fixed rates you set"], request_order: ["Request a sale order", "Staff post it as a sales invoice"],
    request_transfer: ["Request a stock transfer", "Staff approve it before stock moves"], create_task: ["Create a task for staff", "When it isn't sure, it hands over"] };
  const cannot = { post_vouchers: ["Post any voucher", "No sales, purchases or payments"], change_rates: ["Change rates", "Only staff with the rates right"],
    see_costs: ["See cost prices or profit", "Average cost and margins stay hidden"], read_ledgers: ["Read ledgers or balances", "Customer and supplier accounts stay private"],
    manage_users: ["Manage users", "It can't give itself more rights"] };
  view.innerHTML = head("Agent rights", "Rahbar is a user of this ERP, like a salesman with a limited login. These rights are checked on every call it makes.") + `
  <div class="grid2"><div class="panel"><div class="panel-head"><h2>Rahbar can</h2><span class="pill good">${me.rights.length} rights</span></div>
    <div class="rights">${me.rights.map(r => `<div class="right yes"><i>✓</i><div>${can[r][0]}<small>${can[r][1]}</small></div></div>`).join("")}</div></div>
  <div class="panel"><div class="panel-head"><h2>Rahbar cannot</h2><span class="pill bad">Blocked</span></div>
    <div class="rights">${u.agent_denied.map(r => `<div class="right no"><i>✕</i><div>${cannot[r][0]}<small>${cannot[r][1]}</small></div></div>`).join("")}</div></div></div>
  <div class="panel"><div class="panel-head"><h2>Rahbar in the user log</h2><p>Every request, and every attempt outside its rights, is recorded.</p></div>
    ${log.length ? `<table><thead><tr><th>Time</th><th>Action</th><th>Detail</th></tr></thead><tbody>${log.map(l => `<tr><td class="num">${dmy(l.time)}</td><td>${l.action === "blocked" ? '<span class="pill bad">blocked</span>' : `<span class="pill ai">${esc(l.action)}</span>`}</td><td>${esc(l.detail)}</td></tr>`).join("")}</tbody></table>` : '<div class="empty">Rahbar has not made any requests yet.</div>'}</div>`;
};

/* ---------------------------------------------------------------- voucher forms */
let ITEMS = [];
async function loadItems(branch) { ITEMS = await api("/items" + (branch ? `?branch=${branch}` : "")); return ITEMS; }
const itemOpts = (branch, sel) => `<option value="">Choose item…</option>` + ITEMS.map(i =>
  `<option value="${i.id}" ${i.id === sel ? "selected" : ""}>${esc(i.name)}${branch ? ` · ${i.stock[branch] || 0} in stock` : ""}</option>`).join("");

function voucherForm({ title, intro, vtype, partyKind, rateFrom, showPay, toBranch, defBranch }) {
  return async () => {
    const branch0 = defBranch || S.branch || (vtype === "PU" || vtype === "TR" ? "amt" : "amtyres");
    await loadItems(branch0);
    view.innerHTML = head(title, intro) + `<div class="grid3"><form class="panel" id="vf" novalidate>
      <div class="row4"><label class="field"><span>Branch</span><select name="branch">${branchOpts(branch0, false, vtype === "SL")}</select></label>
      ${toBranch ? `<label class="field"><span>To branch</span><select name="to">${branchOpts(branch0 === "amt" ? "amtyres" : "amt")}</select></label>` : ""}
      ${partyKind ? `<label class="field"><span>${partyKind === "customer" ? "Customer" : "Supplier"}</span><select name="party"></select></label>` : ""}
      <label class="field"><span>Date</span><input type="date" name="date" value="${isoToday()}"></label></div>
      <div class="lines"><div class="lines-head"><span>Item</span><span>Qty</span><span>${rateFrom === "none" ? "" : "Rate"}</span><span>${rateFrom === "none" ? "" : "Amount"}</span><span></span></div><div id="lines"></div></div>
      <button type="button" class="btn ghost sm" id="addline" style="justify-self:start">Add line</button>
      <label class="field"><span>Note</span><input name="note" maxlength="300" placeholder="Optional"></label>
      <p class="form-msg" id="msg" role="alert"></p>
      <button class="btn" type="submit">Post ${S.meta.vtypes[vtype].toLowerCase()}</button></form>
      <div class="panel"><h2>Summary</h2><div class="summary"><div class="big"><span>Total</span><b id="tot">0</b></div></div>
      ${showPay ? `<label class="field"><span>Paid now</span><input class="num" name="paid" form="vf" inputmode="decimal" value="0"></label>
        <label class="field"><span>Into account</span><select name="acct" form="vf"></select></label><p class="muted" style="font-size:12.5px" id="paynote"></p>` : ""}
      <div id="posted"></div></div></div>`;
    const f = $("#vf");
    const fillParty = () => {
      const b = f.branch.value;
      if (f.party) {
        const ps = S.meta.parties.filter(p => p.branch_id === b && p.kind === partyKind);
        f.party.innerHTML = (partyKind === "customer" ? `<option value="">Walk-in customer (cash)</option>` : "") + ps.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
      }
      const acct = $('[name="acct"]');
      if (acct) acct.innerHTML = S.meta.accounts.filter(a => a.branch_id === b).map(a => `<option value="${a.id}">${esc(a.name)}</option>`).join("");
    };
    const addLine = (sel) => {
      const d = document.createElement("div"); d.className = "line";
      d.innerHTML = `<select aria-label="Item">${itemOpts(f.branch.value, sel)}</select><input class="num" aria-label="Quantity" inputmode="numeric" value="1">
        <input class="num" aria-label="Rate" inputmode="decimal" ${rateFrom === "none" ? 'type="hidden"' : ""}><output></output><button type="button" class="icon-btn" aria-label="Remove line">×</button><div class="hint"></div>`;
      $("#lines").append(d);
      const [it, q, r] = d.querySelectorAll("select,input");
      it.onchange = () => {
        const i = ITEMS.find(x => x.id === it.value);
        if (i) r.value = rateFrom === "sale" ? i.sale_rate : (i.last_purchase || i.avg_cost || "");
        calc();
      };
      q.oninput = r.oninput = calc;
      d.querySelector(".icon-btn").onclick = () => { d.remove(); calc(); };
      if (sel) it.onchange();
    };
    const calc = () => {
      let t = 0; const b = f.branch.value;
      $("#lines").querySelectorAll(".line").forEach(d => {
        const [it, q, r] = d.querySelectorAll("select,input"); const a = (+q.value || 0) * (+r.value || 0); t += a;
        d.querySelector("output").textContent = rateFrom === "none" ? "" : fmt(a);
        const i = ITEMS.find(x => x.id === it.value), h = d.querySelector(".hint");
        if (i && vtype !== "PU") { const have = i.stock[b] || 0; h.textContent = `${have} in stock at ${bname(b)}`; h.className = "hint" + (have < (+q.value || 0) ? " warn" : ""); } else h.textContent = "";
      });
      $("#tot").textContent = rs(t);
      const paid = $('[name="paid"]');
      if (paid && !paid.dataset.touched) paid.value = (!f.party || !f.party.value) ? Math.round(t) : 0;
      const pn = $("#paynote");
      if (pn) pn.textContent = f.party && f.party.value ? "Anything not paid now goes to this customer's udhar." : (vtype === "SL" ? "Walk-in customers pay in full." : "");
    };
    f.branch.onchange = async () => { await loadItems(f.branch.value); fillParty(); $("#lines").querySelectorAll("select").forEach(s => { const v = s.value; s.innerHTML = itemOpts(f.branch.value, v); }); calc(); };
    if (f.party) f.party.onchange = calc;
    const paid = $('[name="paid"]'); if (paid) paid.oninput = () => { paid.dataset.touched = 1; };
    $("#addline").onclick = () => addLine();
    fillParty(); addLine();
    f.onsubmit = async e => {
      e.preventDefault(); $("#msg").textContent = "";
      const lines = [...$("#lines").querySelectorAll(".line")].map(d => { const [it, q, r] = d.querySelectorAll("select,input"); return { item_id: it.value, qty: +q.value || 0, rate: r.value === "" ? null : +r.value }; }).filter(l => l.item_id);
      const body = { vtype, branch_id: f.branch.value, lines, note: f.note.value, date: f.date.value,
        party_id: f.party && f.party.value ? +f.party.value : null, to_branch_id: f.to ? f.to.value : null,
        account_id: $('[name="acct"]') ? $('[name="acct"]').value : null, paid: paid ? +paid.value || 0 : 0 };
      try {
        const v = await post("/vouchers", body);
        toast(`Posted ${v.code}.`);
        $("#posted").innerHTML = billHtml(v);
        $("#lines").innerHTML = ""; addLine(); if (paid) delete paid.dataset.touched; await loadItems(f.branch.value); calc();
      } catch (err) { $("#msg").textContent = err.message; }
    };
  };
}
function billHtml(v) {
  return `<div class="bill"><b>${esc(v.type_name)} ${v.code}</b><br>${esc(v.branch)}${v.to_branch ? " → " + esc(v.to_branch) : ""} · ${dmy(v.date)}<br>${v.party ? esc(v.party) + "<br>" : ""}<br>` +
    v.lines.map(l => `${l.qty} × ${esc(l.name)}${l.rate ? ` @ ${fmt(l.rate)} = ${fmt(l.amount)}` : ""}`).join("<br>") +
    `<br><br>Total ${fmt(v.amount)}${v.vtype === "SL" || v.vtype === "PU" ? ` · Paid ${fmt(v.paid)} · Balance ${fmt(v.amount - v.paid)}` : ""}${v.source === "rahbar" ? `<br><span style="color:var(--ai)">From Rahbar ${esc(v.ref)}</span>` : ""}</div>`;
}
VIEWS.sale = voucherForm({ title: "Sales invoice", intro: "Sell from a shop's stock, for cash or on udhar. Rates fill in from the fixed sale rates.", vtype: "SL", partyKind: "customer", rateFrom: "sale", showPay: true });
VIEWS.purchase = voucherForm({ title: "Purchase invoice", intro: "The head office buys stock for every branch. The rate you pay updates the average cost.", vtype: "PU", partyKind: "supplier", rateFrom: "cost", showPay: true, defBranch: "amt" });
VIEWS.transfer = voucherForm({ title: "Stock transfer", intro: "Send stock from the head office to a shop. The shop owes the head office for it at average cost.", vtype: "TR", rateFrom: "none", toBranch: true, defBranch: "amt" });

VIEWS.payment = async () => {
  const b0 = S.branch || "amtyres";
  view.innerHTML = head("Cash and bank", "Receive money from customers or pay suppliers, by cash or through the bank.") + `<form class="panel" id="pf" style="max-width:760px">
    <div class="row"><label class="field"><span>Type</span><select name="t"><option value="CR">Receipt from customer · cash</option><option value="BR">Receipt from customer · bank</option><option value="CP">Payment to supplier · cash</option><option value="BP">Payment to supplier · bank</option></select></label>
    <label class="field"><span>Branch</span><select name="branch">${branchOpts(b0)}</select></label></div>
    <div class="row"><label class="field"><span>Party</span><select name="party"></select></label><label class="field"><span>Account</span><select name="acct"></select></label></div>
    <div class="row"><label class="field"><span>Amount</span><input class="num" name="amount" inputmode="decimal"></label><label class="field"><span>Date</span><input type="date" name="date" value="${isoToday()}"></label></div>
    <label class="field"><span>Note</span><input name="note" maxlength="300"></label><p class="form-msg" id="msg" role="alert"></p><button class="btn">Post</button><div id="posted"></div></form>`;
  const f = $("#pf");
  const fill = () => {
    const kind = f.t.value[1] === "R" ? "customer" : "supplier", bank = f.t.value[0] === "B";
    const ps = S.meta.parties.filter(p => p.branch_id === f.branch.value && p.kind === kind);
    f.party.innerHTML = ps.length ? ps.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join("") : `<option value="">No ${kind}s at this branch</option>`;
    f.acct.innerHTML = S.meta.accounts.filter(a => a.branch_id === f.branch.value && (a.kind === "bank") === bank).map(a => `<option value="${a.id}">${esc(a.name)}</option>`).join("");
  };
  f.t.onchange = f.branch.onchange = fill; fill();
  f.onsubmit = async e => {
    e.preventDefault();
    try { const v = await post("/vouchers", { vtype: f.t.value, branch_id: f.branch.value, party_id: +f.party.value || null, account_id: f.acct.value, amount: +f.amount.value || 0, note: f.note.value, date: f.date.value });
      toast(`Posted ${v.code}.`); $("#msg").textContent = ""; f.amount.value = ""; S.meta.parties = await api("/parties"); }
    catch (err) { $("#msg").textContent = err.message; }
  };
};
VIEWS.expense = async () => {
  const b0 = S.branch || "amtyres";
  view.innerHTML = head("Expense", "Rent, salaries, bills and daily spending, by branch and expense head.") + `<form class="panel" id="ef" style="max-width:760px">
    <div class="row"><label class="field"><span>Branch</span><select name="branch">${branchOpts(b0)}</select></label><label class="field"><span>Expense head</span><select name="head">${S.meta.expense_heads.map(h => `<option>${esc(h)}</option>`).join("")}</select></label></div>
    <div class="row"><label class="field"><span>Paid from</span><select name="acct"></select></label><label class="field"><span>Amount</span><input class="num" name="amount" inputmode="decimal"></label></div>
    <div class="row"><label class="field"><span>Date</span><input type="date" name="date" value="${isoToday()}"></label><label class="field"><span>Note</span><input name="note" maxlength="300"></label></div>
    <p class="form-msg" id="msg" role="alert"></p><button class="btn">Post expense</button></form>`;
  const f = $("#ef");
  const fill = () => f.acct.innerHTML = S.meta.accounts.filter(a => a.branch_id === f.branch.value).map(a => `<option value="${a.id}">${esc(a.name)}</option>`).join("");
  f.branch.onchange = fill; fill();
  f.onsubmit = async e => { e.preventDefault();
    try { const v = await post("/vouchers", { vtype: "EX", branch_id: f.branch.value, account_id: f.acct.value, amount: +f.amount.value || 0, head: f.head.value, note: f.note.value, date: f.date.value });
      toast(`Posted ${v.code}.`); f.amount.value = ""; $("#msg").textContent = ""; } catch (err) { $("#msg").textContent = err.message; } };
};

/* ---------------------------------------------------------------- lists and reports */
function openVoucher(id) {
  api(`/vouchers/${id}`).then(v => {
    $("#modal").innerHTML = `<div class="modal" role="dialog" aria-modal="true" aria-label="${esc(v.type_name)} ${v.code}"><div class="panel"><div class="panel-head"><h2>${esc(v.type_name)} ${v.code}</h2><button class="btn ghost sm" id="mclose">Close</button></div>
      ${billHtml(v)}<p class="muted" style="font-size:12.5px">Posted by ${esc(v.created_by_name)} on ${dmy(v.created_at)}.</p></div></div>`;
    const close = () => $("#modal").innerHTML = "";
    $("#mclose").onclick = close; $(".modal").onclick = e => { if (e.target.classList.contains("modal")) close(); };
    document.addEventListener("keydown", function k(e) { if (e.key === "Escape") { close(); document.removeEventListener("keydown", k); } });
    $("#mclose").focus();
  });
}
VIEWS.sales = async () => {
  const rows = await api(`/vouchers?vtype=SL&limit=120${S.branch ? "&branch=" + S.branch : ""}`);
  view.innerHTML = head("Sales vouchers", "The latest sales invoices. Click one to see the bill.") + `<div class="panel"><div class="tbl-wrap"><table><thead><tr><th>No.</th><th>Date</th><th>Branch</th><th>Customer</th><th>Items</th><th class="n">Amount</th><th class="n">Paid</th></tr></thead><tbody>
    ${rows.map(v => `<tr class="click" data-v="${v.id}"><td><span class="code">${v.code}</span>${v.source === "rahbar" ? ' <span class="pill ai">Rahbar</span>' : ""}</td><td class="num">${dmy(v.date)}</td><td>${esc(v.branch)}</td><td>${esc(v.party || "Walk-in")}</td><td>${v.lines.map(l => `${l.qty} × ${esc(l.name)}`).join("<br>")}</td><td class="n">${fmt(v.amount)}</td><td class="n ${v.paid < v.amount ? "neg" : ""}">${fmt(v.paid)}</td></tr>`).join("")}</tbody></table></div></div>`;
  view.querySelectorAll("[data-v]").forEach(r => r.onclick = () => openVoucher(r.dataset.v));
};
function ledgerView(kind) {
  return async () => {
    const b0 = kind === "supplier" ? "amt" : (S.branch && S.branch !== "amt" ? S.branch : "amtyres");
    view.innerHTML = head(kind === "customer" ? "Customer ledger" : "Supplier ledger", kind === "customer" ? "Udhar by customer, with every sale and payment." : "What the head office owes each supplier.") +
      `<div class="toolbar"><select id="lb" aria-label="Branch">${branchOpts(b0, false, kind === "customer")}</select><select id="lp" aria-label="Party"></select></div><div id="lout"></div>`;
    const fill = async () => {
      const ps = await api(`/parties?branch=${$("#lb").value}&kind=${kind}`);
      $("#lp").innerHTML = ps.map(p => `<option value="${p.id}">${esc(p.name)} · ${fmt(Math.abs(p.balance))}</option>`).join("");
      let extra = "";
      if (kind === "customer") {
        const ag = await api(`/aging?branch=${$("#lb").value}`);
        extra = `<div class="panel"><div class="panel-head"><h2>Aging</h2><p>How long udhar has been outstanding.</p></div><table><thead><tr><th>Customer</th><th class="n">0–30 days</th><th class="n">31–60</th><th class="n">61–90</th><th class="n">90+</th><th class="n">Balance</th></tr></thead><tbody>${ag.map(a => `<tr><td>${esc(a.party)}</td><td class="n">${fmt(a["0-30"])}</td><td class="n">${fmt(a["31-60"])}</td><td class="n">${fmt(a["61-90"])}</td><td class="n">${fmt(a["90+"])}</td><td class="n"><b>${fmt(a.balance)}</b></td></tr>`).join("") || '<tr><td colspan="6" class="muted">No udhar outstanding.</td></tr>'}</tbody></table></div>`;
      }
      S._extra = extra; show();
    };
    const show = async () => {
      if (!$("#lp").value) { $("#lout").innerHTML = '<div class="empty">No parties at this branch.</div>' + S._extra; return; }
      const l = await api(`/ledger?account=party:${$("#lp").value}`);
      const sign = kind === "supplier" ? -1 : 1;
      $("#lout").innerHTML = `<div class="panel"><div class="tbl-wrap"><table><thead><tr><th>Date</th><th>Voucher</th><th>Detail</th><th class="n">Debit</th><th class="n">Credit</th><th class="n">Balance</th></tr></thead><tbody>
        <tr><td></td><td></td><td class="muted">Opening</td><td></td><td></td><td class="n">${fmt(sign * l.opening)}</td></tr>
        ${l.rows.map(r => `<tr class="click" data-v="${r.voucher_id}"><td class="num">${dmy(r.date)}</td><td><span class="code">${r.code}</span></td><td>${esc(r.note || "")}</td><td class="n">${r.debit ? fmt(r.debit) : ""}</td><td class="n">${r.credit ? fmt(r.credit) : ""}</td><td class="n">${fmt(sign * r.balance)}</td></tr>`).join("")}</tbody>
        <tfoot><tr><td colspan="5">Closing balance ${kind === "customer" ? "(receivable)" : "(payable)"}</td><td class="n">${fmt(sign * l.closing)}</td></tr></tfoot></table></div></div>` + S._extra;
      view.querySelectorAll("[data-v]").forEach(r => r.onclick = () => openVoucher(r.dataset.v));
    };
    $("#lb").onchange = fill; $("#lp").onchange = show; fill();
  };
}
VIEWS.customers = ledgerView("customer");
VIEWS.suppliers = ledgerView("supplier");

VIEWS.stock = async () => {
  const b = S.branch;
  const rows = await api("/stock" + (b ? `?branch=${b}` : ""));
  const br = S.meta.branches;
  view.innerHTML = head("Stock report", "Live stock calculated from every purchase, transfer and sale voucher.", `<input id="q" placeholder="Search size or brand" aria-label="Search">`) +
    `<div class="panel"><div class="tbl-wrap"><table><thead><tr><th>Item</th>${br.map(x => `<th class="n">${esc(x.name_en.replace(" Tyres", ""))}</th>`).join("")}<th class="n">Total</th><th class="n">Avg cost</th><th class="n">Value</th></tr></thead><tbody id="sb"></tbody></table></div></div>`;
  const draw = () => {
    const q = $("#q").value.toLowerCase();
    $("#sb").innerHTML = rows.filter(r => !q || r.name.toLowerCase().includes(q)).map(r => `<tr><td>${esc(r.name)}</td>${br.map(x => `<td class="n ${x.id === b ? "pos" : ""}">${r.stock[x.id] || "–"}</td>`).join("")}<td class="n ${r.total < r.reorder_level ? "neg" : ""}"><b>${r.total}</b></td><td class="n">${fmt(r.avg_cost)}</td><td class="n">${fmt(r.value)}</td></tr>`).join("");
  };
  $("#q").oninput = draw; draw();
};
VIEWS.items = async () => {
  const rows = await loadItems();
  view.innerHTML = head("Items and rates", "Each tyre is added once and shared by every branch. Sale rates are fixed here, and Rahbar quotes exactly these.", `<input id="q" placeholder="Search size or brand" aria-label="Search">`) +
    `<div class="panel"><div class="tbl-wrap"><table><thead><tr><th>Code</th><th>Company</th><th>Model</th><th>Size</th><th class="n">Stock</th><th class="n">Avg cost</th><th class="n">Margin</th><th class="n">Sale rate</th><th></th></tr></thead><tbody id="ib"></tbody></table></div></div>`;
  const draw = () => {
    const q = $("#q").value.toLowerCase();
    $("#ib").innerHTML = rows.filter(r => !q || r.name.toLowerCase().includes(q)).map(r => `<tr data-id="${r.id}"><td class="num muted">${r.id}</td><td>${esc(r.brand)}<span class="sub">${esc(r.tier)} · ${esc(r.origin)}</span></td><td>${esc(r.model)}</td><td class="num">${esc(r.size)}</td><td class="n">${r.total}</td><td class="n">${fmt(r.avg_cost)}</td><td class="n">${r.avg_cost ? Math.round(100 * (r.sale_rate - r.avg_cost) / r.sale_rate) + "%" : "–"}</td>
      <td class="n"><input class="rate-in" value="${r.sale_rate}" inputmode="decimal" aria-label="Sale rate for ${esc(r.name)}"></td><td><button class="btn ghost sm">Save</button></td></tr>`).join("");
    $("#ib").querySelectorAll("tr").forEach(tr => tr.querySelector("button").onclick = async () => {
      const v = +tr.querySelector("input").value;
      try { const r = await api(`/items/${tr.dataset.id}`, { method: "PATCH", body: JSON.stringify({ sale_rate: v }) });
        rows.find(x => x.id === tr.dataset.id).sale_rate = r.new_rate; toast(`Saved. Rahbar now quotes ${rs(r.new_rate)}.`);
        tr.classList.remove("flash"); void tr.offsetWidth; tr.classList.add("flash"); }
      catch (err) { toast(err.message, true); }
    });
  };
  $("#q").oninput = draw; draw();
};
VIEWS.cashbook = async () => {
  const b0 = S.branch || "amtyres";
  view.innerHTML = head("Cash book", "Every cash and bank movement for one day.") + `<div class="toolbar"><select id="cb">${branchOpts(b0)}</select><input type="date" id="cd" value="${isoToday()}"></div><div id="cout"></div>`;
  const show = async () => {
    const d = await api(`/cashbook?branch=${$("#cb").value}&date=${$("#cd").value}`);
    $("#cout").innerHTML = d.accounts.map(a => `<div class="panel"><div class="panel-head"><h2>${esc(a.account)}</h2><p class="num">Opening ${fmt(a.opening)} · Closing ${fmt(a.closing)}</p></div>
      ${a.rows.length ? `<table><thead><tr><th>Voucher</th><th>Detail</th><th class="n">In</th><th class="n">Out</th><th class="n">Balance</th></tr></thead><tbody>${a.rows.map(r => `<tr class="click" data-v="${r.voucher_id}"><td><span class="code">${r.code}</span></td><td>${esc(r.note || "")}</td><td class="n pos">${r.debit ? fmt(r.debit) : ""}</td><td class="n neg">${r.credit ? fmt(r.credit) : ""}</td><td class="n">${fmt(r.balance)}</td></tr>`).join("")}</tbody></table>` : '<div class="empty">No entries on this day.</div>'}</div>`).join("");
    view.querySelectorAll("[data-v]").forEach(r => r.onclick = () => openVoucher(r.dataset.v));
  };
  $("#cb").onchange = $("#cd").onchange = show; show();
};
VIEWS.profit = async () => {
  const t = isoToday(), m0 = t.slice(0, 8) + "01";
  view.innerHTML = head("Profit and loss", "Sales minus cost of goods at average cost, minus expenses. By branch.") + `<div class="toolbar"><label class="field"><span>From</span><input type="date" id="ps" value="${m0}"></label><label class="field"><span>To</span><input type="date" id="pe" value="${t}"></label></div><div id="pout"></div>`;
  const show = async () => {
    const d = await api(`/profit?start=${$("#ps").value}&end=${$("#pe").value}`);
    const g = d.group;
    $("#pout").innerHTML = `<div class="panel"><div class="tbl-wrap"><table><thead><tr><th>Branch</th><th class="n">Sales</th><th class="n">Cost of goods</th><th class="n">Gross profit</th><th class="n">Margin</th><th class="n">Expenses</th><th class="n">Net profit</th></tr></thead><tbody>
      ${d.branches.map(b => `<tr><td>${esc(b.branch)}</td><td class="n">${fmt(b.sales)}</td><td class="n">${fmt(b.cogs)}</td><td class="n">${fmt(b.gross)}</td><td class="n">${b.margin}%</td><td class="n">${fmt(b.expense_total)}</td><td class="n ${b.net < 0 ? "neg" : "pos"}"><b>${fmt(b.net)}</b></td></tr>`).join("")}</tbody>
      <tfoot><tr><td>Group</td><td class="n">${fmt(g.sales)}</td><td class="n">${fmt(g.cogs)}</td><td class="n">${fmt(g.gross)}</td><td class="n">${g.margin}%</td><td class="n">${fmt(g.expense_total)}</td><td class="n">${fmt(g.net)}</td></tr></tfoot></table></div></div>
      <div class="panel"><h2>Expenses by head</h2><table><tbody>${Object.entries(g.expenses).map(([k, v]) => `<tr><td>${esc(k)}</td><td class="n">${fmt(v)}</td></tr>`).join("")}</tbody></table></div>`;
  };
  $("#ps").onchange = $("#pe").onchange = show; show();
};
VIEWS.users = async () => {
  const u = await api("/users");
  view.innerHTML = head("Users and rights", "The head office gives each person access to their branch. Rahbar has its own login with limited rights.") +
    `<div class="panel"><table><thead><tr><th>User</th><th>Role</th><th>Branch</th><th>Rights</th></tr></thead><tbody>${u.users.map(x => `<tr><td><b>${esc(x.name)}</b></td><td>${x.is_agent ? '<span class="pill ai">AI agent</span>' : esc(x.role)}</td><td>${x.branch_id ? esc(bname(x.branch_id)) : "All, read only"}</td>
      <td>${x.rights.map(r => `<span class="pill ${x.is_agent ? "ai" : "muted"}">${esc(r.replace(/_/g, " "))}</span>`).join(" ")}</td></tr>`).join("")}</tbody></table></div>`;
};
VIEWS.userlog = async () => {
  const l = await api("/userlog?limit=200");
  view.innerHTML = head("User log", "Who did what, and when. Rahbar's requests and blocked attempts are here too.") +
    `<div class="panel"><div class="tbl-wrap"><table><thead><tr><th>Time</th><th>User</th><th>Action</th><th>Detail</th></tr></thead><tbody>${l.map(x => `<tr><td class="num">${dmy(x.time)}</td><td>${x.user_id === "rahbar" ? '<span class="pill ai">Rahbar</span>' : esc(x.user)}</td><td>${x.action === "blocked" ? '<span class="pill bad">blocked</span>' : esc(x.action)}</td><td>${esc(x.detail)}</td></tr>`).join("") || '<tr><td colspan="4" class="muted">No entries.</td></tr>'}</tbody></table></div></div>`;
};


/* ---------------------------------------------------------------- owner copilot: daily brief, smart actions, ask your books */
const LV = { high: ["bad", "Act today"], medium: ["warn", "Look this week"], low: ["muted", "For the record"] };
const flagRow = f => `<div class="flag ${f.level}"><span class="pill ${LV[f.level][0]}">${esc(f.kind)}</span><span>${esc(f.text)}</span>${f.voucher_id ? `<button class="btn ghost sm" data-ov="${f.voucher_id}">Open voucher</button>` : ""}</div>`;
const wireFlags = root => root.querySelectorAll("[data-ov]").forEach(b => b.onclick = () => openVoucher(b.dataset.ov));

async function briefPanel() {
  const s = await api("/smart");
  const c = s.brief.counts;
  return { s, html: `<div class="panel brief"><div class="panel-head"><div><h2>Today's brief</h2><p>What the books say needs you today. Read from posted vouchers, not guessed.</p></div>
      <div class="toolbar"><button class="btn ghost sm" data-go="ask">Ask your books</button><button class="btn sm" data-go="smart">Open smart actions</button></div></div>
    <div class="brief-grid">
      <button class="stat" data-go="smart"><span>Reorder</span><b>${c.reorder} items</b><small>${rs(c.reorder_value)} to buy</small></button>
      <button class="stat" data-go="smart"><span>Move between shops</span><b>${c.rebalance} moves</b><small>${rs(c.rebalance_value)} idle stock put to work</small></button>
      <button class="stat" data-go="smart"><span>Udhar overdue</span><b>${c.overdue} customers</b><small>${rs(c.overdue_value)} past credit days</small></button>
      <button class="stat" data-go="smart"><span>Missed in chat</span><b>${s.lost.asks} asks</b><small>About ${rs(s.lost.estimated_value)} of sales</small></button>
    </div>
    <div class="flags">${s.brief.flags.length ? s.brief.flags.slice(0, 5).map(flagRow).join("") : '<div class="empty">Nothing unusual in the books.</div>'}</div></div>` };
}

VIEWS.smart = async () => {
  const s = await api("/smart");
  const ro = s.reorder, sup = ro.suppliers;
  const c = s.brief.counts;
  view.innerHTML = head("Smart actions", "Suggestions worked out from the books and from what customers asked Rahbar. Each one is a voucher you approve. Nothing posts by itself.",
    `<span class="pill ai">${s.queue.length} waiting for approval</span>`) + `
  <div class="kpis four">
    <div class="kpi"><span>To reorder</span><b>${rs(c.reorder_value)}</b><small>${c.reorder} items, ${ro.cover_days} days of cover</small></div>
    <div class="kpi"><span>Idle stock to move</span><b>${rs(c.rebalance_value)}</b><small>${c.rebalance} shop-to-shop moves</small></div>
    <div class="kpi bad"><span>Udhar overdue</span><b>${rs(c.overdue_value)}</b><small>${c.overdue} customers past credit days</small></div>
    <div class="kpi ai"><span>Lost in chat</span><b>${rs(s.lost.estimated_value)}</b><small>${s.lost.asks} asks for stock we don't carry</small></div>
  </div>
  ${s.queue.length ? `<div class="panel ai"><div class="panel-head"><h2>Waiting for your approval</h2><p>Purchase orders and transfers made from the suggestions below.</p></div>
    <div style="display:grid;gap:10px">${s.queue.map(v => `<div class="req" data-q="${v.id}"><div class="ic">${svg(v.vtype === "PU" ? "buy" : "move")}</div>
      <div><div><span class="code">${v.code}</span> <b>${v.vtype === "PU" ? `Purchase order: ${v.lines.length} items from ${esc(v.party)}` : `Transfer: ${v.lines[0].qty} × ${esc(v.lines[0].name)}`}</b></div>
      <div class="meta">${v.vtype === "PU" ? `${rs(v.amount)} on credit, stock arrives at ${esc(v.branch)}` : `${esc(v.branch)} → ${esc(v.to_branch)}`}</div></div>
      <div class="acts"><button class="btn good sm" data-ok>${v.vtype === "PU" ? "Post purchase" : "Approve transfer"}</button><button class="btn danger sm" data-no>Reject</button></div></div>`).join("")}</div></div>` : ""}
  <div class="panel"><div class="panel-head"><div><h2>Reorder for the head office</h2><p>Reorder point = sales per day × ${ro.lead_days} days lead time + 50% safety, and never below the item's reorder level. Sizes customers asked Rahbar for get at least a set of 4.</p></div></div>
    ${ro.suggestions.length ? `<div class="tbl-wrap"><table class="pick"><thead><tr><th><input type="checkbox" id="rall" checked aria-label="Select all"></th><th>Item</th><th class="n">Stock</th><th class="n">Per day</th><th class="n">Days left</th><th>Why</th><th class="n">Buy</th><th class="n">Rate</th><th class="n">Amount</th></tr></thead><tbody>
      ${ro.suggestions.map((x, i) => `<tr data-i="${i}"><td><input type="checkbox" checked aria-label="Buy ${esc(x.name)}"></td><td><b>${esc(x.name)}</b>${x.chat_asks ? ` <span class="pill ai">asked ${x.chat_asks}× in chat</span>` : ""}</td><td class="n">${x.stock}</td><td class="n">${x.per_day}</td><td class="n ${x.days_left != null && x.days_left < 30 ? "neg" : ""}">${x.days_left ?? "–"}</td><td class="muted small">${esc(x.why)}</td>
        <td class="n"><input class="rate-in qty" type="number" min="1" step="1" value="${x.qty}" aria-label="Quantity"></td><td class="n">${fmt(x.rate)}</td><td class="n amt">${fmt(x.amount)}</td></tr>`).join("")}</tbody></table></div>
      <div class="toolbar"><label class="field"><span>Supplier</span><select id="rsup">${sup.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join("")}</select></label>
        <span class="spacer"></span><b class="num" id="rtot"></b><button class="btn" id="rgo">Create purchase order</button></div>` : '<div class="empty">Stock covers the next month. Nothing to buy.</div>'}
    ${ro.not_stocked.length ? `<div class="note"><b>Customers asked for sizes you don't carry:</b> ${ro.not_stocked.map(x => `${esc(x.key)} (${x.asks}×)`).join(", ")}. Worth a call to a supplier.</div>` : ""}</div>
  <div class="grid2">
    <div class="panel"><div class="panel-head"><div><h2>Move stock between shops</h2><p>Idle at one shop, running out at another. A transfer costs nothing; a lost sale does.</p></div></div>
      ${s.rebalance.length ? `<div style="display:grid;gap:8px">${s.rebalance.map((r, i) => `<div class="move" data-m="${i}"><div><b>${r.qty} × ${esc(r.name)}</b>
        <span class="sub">${esc(r.from_name)} has ${r.from_stock} (${r.from_days == null ? "not selling there" : r.from_days + " days of stock"}) · ${esc(r.to_name)} has ${r.to_stock} (${r.to_days} days)</span></div>
        <button class="btn ghost sm" data-mv>Request transfer</button></div>`).join("")}</div>` : '<div class="empty">Every shop has what it sells.</div>'}</div>
    <div class="panel"><div class="panel-head"><div><h2>Udhar recovery</h2><p>Oldest unpaid bills first. Reminders are written for you in the customer's language; you send them from your own WhatsApp.</p></div>
      <label class="field"><span>Reminder language</span><select id="rlang"><option value="ur-roman">Roman Urdu</option><option value="ur">Urdu</option><option value="en">English</option></select></label></div>
      <div style="display:grid;gap:8px" id="recov">${s.recovery.slice(0, 8).map((r, i) => `<div class="debt" data-r="${i}"><div class="debt-top"><div><b>${esc(r.party)}</b> <span class="sub">${esc(r.branch)} · oldest bill ${r.oldest_days} days${r.days_since_payment != null ? ` · last paid ${r.days_since_payment} days ago` : " · never paid"}</span></div>
        <div class="n"><b class="num">${rs(r.balance)}</b>${r.overdue ? `<span class="sub neg">${rs(r.overdue)} overdue</span>` : '<span class="sub">within credit</span>'}</div></div>
        <div class="msg" dir="auto"></div>
        <div class="toolbar"><span class="pill ${r.level === "high" ? "bad" : r.level === "medium" ? "warn" : "muted"}">Risk ${r.risk}</span><span class="spacer"></span><button class="btn ghost sm" data-copy>Copy</button><a class="btn ghost sm" data-wa target="_blank" rel="noopener">Open WhatsApp</a></div></div>`).join("")}</div></div>
  </div>
  <div class="panel"><div class="panel-head"><h2>Everything the brief found</h2><p>Sales below cost, big discounts, unusual expenses, stock-outs customers asked about, and what the ERP refused Rahbar.</p></div>
    <div class="flags">${s.brief.flags.map(flagRow).join("") || '<div class="empty">Nothing unusual.</div>'}</div></div>
  ${s.done.length ? `<div class="panel"><div class="panel-head"><h2>Recently decided</h2></div><table><tbody>${s.done.map(v => `<tr><td><span class="code">${v.code}</span></td><td>${v.vtype === "PU" ? `Purchase order, ${v.lines.length} items` : `${v.lines[0].qty} × ${esc(v.lines[0].name)}`}</td><td>${v.status === "approved" ? `<span class="pill good">Posted as ${esc(v.ref)}</span>` : '<span class="pill bad">Rejected</span>'}</td></tr>`).join("")}</tbody></table></div>` : ""}`;
  wireFlags(view);
  // reorder
  const rows = [...view.querySelectorAll("table.pick tbody tr")];
  const total = () => {
    let t = 0, n = 0;
    rows.forEach(tr => { const x = ro.suggestions[tr.dataset.i]; const q = +tr.querySelector(".qty").value || 0; tr.querySelector(".amt").textContent = fmt(q * x.rate);
      if (tr.querySelector("input[type=checkbox]").checked && q > 0) { t += q * x.rate; n++; } });
    if ($("#rtot")) { $("#rtot").textContent = `${n} items · ${rs(t)}`; $("#rgo").disabled = !n; }
  };
  view.querySelectorAll("table.pick input").forEach(i => i.oninput = total);
  if ($("#rall")) $("#rall").onchange = e => { rows.forEach(tr => tr.querySelector("input[type=checkbox]").checked = e.target.checked); total(); };
  total();
  if ($("#rgo")) $("#rgo").onclick = async e => {
    const lines = rows.filter(tr => tr.querySelector("input[type=checkbox]").checked).map(tr => { const x = ro.suggestions[tr.dataset.i]; return { item_id: x.item_id, qty: +tr.querySelector(".qty").value, rate: x.rate }; }).filter(l => l.qty > 0);
    e.target.disabled = true;
    try { const v = await post("/smart/reorder", { supplier_id: +$("#rsup").value, lines }); toast(`${v.code} is waiting for your approval: ${rs(v.amount)}.`); VIEWS.smart(); }
    catch (err) { toast(err.message, true); e.target.disabled = false; }
  };
  // rebalance
  view.querySelectorAll("[data-m]").forEach(row => row.querySelector("[data-mv]").onclick = async e => {
    const r = s.rebalance[row.dataset.m]; e.target.disabled = true;
    try { const v = await post("/smart/transfer", { item_id: r.item_id, from: r.from, to: r.to, qty: r.qty }); toast(`${v.code} is waiting for your approval.`); VIEWS.smart(); }
    catch (err) { toast(err.message, true); e.target.disabled = false; }
  });
  // recovery messages
  const paint = () => {
    const L = $("#rlang").value;
    view.querySelectorAll("[data-r]").forEach(row => {
      const r = s.recovery[row.dataset.r], m = r.messages[L];
      const box = row.querySelector(".msg"); box.textContent = m; box.classList.toggle("ur", L === "ur");
      row.querySelector("[data-wa]").href = "https://wa.me/?text=" + encodeURIComponent(m);
      row.querySelector("[data-wa]").onclick = () => post("/smart/remind", { party_id: r.party_id, language: L }).catch(() => {});
      row.querySelector("[data-copy]").onclick = async () => {
        try { await navigator.clipboard.writeText(m); toast("Reminder copied."); } catch { toast("Select the text and copy it.", true); }
        post("/smart/remind", { party_id: r.party_id, language: L }).catch(() => {});
      };
    });
  };
  if ($("#rlang")) { $("#rlang").onchange = paint; paint(); }
  // approval queue
  view.querySelectorAll("[data-q]").forEach(row => {
    row.querySelector("[data-ok]").onclick = async e => { e.target.disabled = true;
      try { const v = await post(`/inbox/${row.dataset.q}/approve`, {}); toast(`Posted ${v.code}. Stock and books are updated.`); VIEWS.smart(); } catch (err) { toast(err.message, true); e.target.disabled = false; } };
    row.querySelector("[data-no]").onclick = async () => { try { await post(`/inbox/${row.dataset.q}/reject`, { reason: "Not now" }); toast("Rejected."); VIEWS.smart(); } catch (err) { toast(err.message, true); } };
  });
};

/* Ask your books */
S.askLog = [];
const ROUTE_NAME = { profit: "Profit and loss", sales: "Sales vouchers", smart: "Smart actions", customers: "Customer ledger", suppliers: "Supplier ledger", stock: "Stock report", cashbook: "Cash book", dashboard: "Dashboard", agent: "Agent rights" };
function answerHtml(a) {
  const rtl = a.lang === "ur" || a.lang === "ar";
  let h = `<div class="ans-text ${rtl ? a.lang : ""}" dir="${rtl ? "rtl" : "ltr"}">${esc(a.answer)}</div>`;
  if (a.cards) h += `<div class="ans-cards">${a.cards.map(([k, v]) => `<div><span>${esc(k)}</span><b class="num">${typeof v === "number" && Math.abs(v) >= 1000 ? rs(v) : fmt(v)}</b></div>`).join("")}</div>`;
  if (a.table) h += `<div class="tbl-wrap"><table><thead><tr>${a.table.cols.map((c, i) => `<th class="${typeof (a.table.rows[0] || [])[i] === "number" ? "n" : ""}">${esc(c)}</th>`).join("")}</tr></thead><tbody>${a.table.rows.map(r => `<tr>${r.map((v, i) => `<td class="${typeof v === "number" ? "n" : ""}">${typeof v === "number" ? (Number.isInteger(v) ? fmt(v) : v) : esc(v)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  if (a.flags) h += `<div class="flags">${a.flags.slice(0, 6).map(flagRow).join("")}</div>`;
  h += `<div class="ans-src"><span class="muted">From</span>${(a.source || []).map(s => `<button class="btn ghost sm" data-go="${s.view}">${esc(s.report)}</button>`).join("")}<span class="muted small">${dmy(a.period[0])} to ${dmy(a.period[1])}</span></div>`;
  return h;
}
VIEWS.ask = async () => {
  const sug = S.askSug || (S.askSug = await api("/ask/suggestions"));
  const voice = "webkitSpeechRecognition" in window || "SpeechRecognition" in window;
  view.innerHTML = head("Ask your books", "Ask in English, Urdu, Roman Urdu or Arabic. Every number comes from a report in this ERP, and the answer says which one, so you can check it.") + `
  <div class="ask">
    <form id="askf" class="ask-bar" autocomplete="off"><input id="askq" placeholder="Is mahine Tyre Track ka munafa kitna hai?" aria-label="Ask a question about your books" maxlength="300" dir="auto">
      ${voice ? `<select id="asklang" aria-label="Voice language"><option value="ur-PK">Urdu voice</option><option value="en-US">English voice</option><option value="ar-SA">Arabic voice</option></select><button type="button" class="btn ghost" id="askmic" aria-label="Ask by voice">${svg("mic")}</button>` : ""}
      <button class="btn" type="submit">Ask</button></form>
    <div class="chips">${[...sug.en.slice(0, 4), ...sug["ur-roman"].slice(0, 3), ...sug.ur.slice(0, 2), ...(sug.ar || []).slice(0, 2)].map(q => `<button type="button" class="chip" dir="auto">${esc(q)}</button>`).join("")}</div>
    <div id="asklog" class="ask-log" aria-live="polite">${S.askLog.map(x => `<div class="qa"><div class="q" dir="auto">${esc(x.q)}</div><div class="a">${answerHtml(x.a)}</div></div>`).join("") || `<div class="empty">Try a chip above. Answers work offline: no AI model reads your books, the ERP does the sums.</div>`}</div>
  </div>`;
  const ask = async q => {
    q = q.trim(); if (!q) return;
    $("#askq").value = "";
    try { const a = await post("/ask", { q }); S.askLog.unshift({ q, a }); S.askLog = S.askLog.slice(0, 12); VIEWS.ask(); }
    catch (err) { toast(err.message, true); }
  };
  $("#askf").onsubmit = e => { e.preventDefault(); ask($("#askq").value); };
  view.querySelectorAll(".chip").forEach(c => c.onclick = () => ask(c.textContent));
  wireFlags(view);
  if (voice) $("#askmic").onclick = () => {
    const R = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
    R.lang = $("#asklang").value; R.interimResults = false;
    $("#askmic").classList.add("rec");
    R.onresult = e => ask(e.results[0][0].transcript);
    R.onerror = e => toast(e.error === "not-allowed" ? "Allow the microphone to ask by voice." : "Didn't catch that. Try again.", true);
    R.onend = () => $("#askmic") && $("#askmic").classList.remove("rec");
    try { R.start(); } catch { toast("Voice is not available here.", true); }
  };
  $("#askq").focus();
};

/* Command palette: Ctrl+K or / opens it. Jump to any screen, or type a question for the books. */
function palette() {
  if ($(".palette")) return;
  const items = NAV.flatMap(([g, list]) => list.map(([id, label, ic]) => ({ id, label, ic, g: g || "Home" })));
  const m = document.createElement("div");
  m.className = "modal palette-wrap";
  m.innerHTML = `<div class="palette" role="dialog" aria-modal="true" aria-label="Go to or ask"><input id="pq" placeholder="Go to a screen, or ask your books…" aria-label="Go to a screen or ask a question" dir="auto"><div class="pl" role="listbox"></div><div class="pk muted"><span>↑↓ to move</span><span>Enter to open</span><span>Esc to close</span></div></div>`;
  document.body.append(m);
  let sel = 0, shown = [];
  const close = () => m.remove();
  const draw = () => {
    const q = $("#pq").value.trim().toLowerCase();
    shown = items.filter(x => !q || x.label.toLowerCase().includes(q) || x.g.toLowerCase().includes(q)).slice(0, 8);
    if (q.length > 2) shown.push({ id: "ask", label: `Ask the books: “${$("#pq").value.trim()}”`, ic: "spark", g: "Question", q: $("#pq").value.trim() });
    sel = Math.min(sel, shown.length - 1);
    m.querySelector(".pl").innerHTML = shown.map((x, i) => `<button role="option" aria-selected="${i === sel}" class="${i === sel ? "on" : ""}" data-k="${i}">${svg(x.ic)}<span>${esc(x.label)}</span><small>${esc(x.g)}</small></button>`).join("");
    m.querySelectorAll("[data-k]").forEach(b => b.onclick = () => pick(shown[b.dataset.k]));
  };
  const pick = async x => {
    if (!x) return; close();
    if (x.q) { go("ask"); try { const a = await post("/ask", { q: x.q }); S.askLog.unshift({ q: x.q, a }); VIEWS.ask(); } catch (err) { toast(err.message, true); } }
    else go(x.id);
  };
  $("#pq").oninput = () => { sel = 0; draw(); };
  $("#pq").onkeydown = e => {
    if (e.key === "ArrowDown") { sel = (sel + 1) % shown.length; draw(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { sel = (sel - 1 + shown.length) % shown.length; draw(); e.preventDefault(); }
    else if (e.key === "Enter") { pick(shown[sel]); e.preventDefault(); }
    else if (e.key === "Escape") close();
  };
  m.onclick = e => { if (e.target === m) close(); };
  draw(); $("#pq").focus();
}
document.addEventListener("keydown", e => {
  const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
  if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !typing)) { e.preventDefault(); palette(); }
});

/* ---------------------------------------------------------------- start */
(async () => {
  try { S.meta = await api("/meta"); }
  catch (e) { view.innerHTML = `<div class="empty">${esc(e.message)}</div>`; return; }
  $("#scope").innerHTML = branchOpts("", true);
  $("#scope").onchange = () => { S.branch = $("#scope").value; go(S.route); };
  $("#who").textContent = S.meta.user.name;
  if ($("#kbar")) $("#kbar").onclick = palette;
  if ($("#menu")) $("#menu").onclick = () => { const o = $(".side").classList.toggle("open"); $("#menu").setAttribute("aria-expanded", o); $("#menu").textContent = o ? "Close" : "Menu"; };
  $("#today").textContent = dmy(isoToday());
  const r = (location.hash || "#dashboard").slice(1);
  await refreshBadge();
  go(VIEWS[r] ? r : "dashboard");
  setInterval(refreshBadge, 8000);
})();
})();
