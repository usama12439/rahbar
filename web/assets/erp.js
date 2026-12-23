const $ = (s) => document.querySelector(s);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const TITLES = { overview: "Overview", products: "Products and rates", vouchers: "Stock vouchers", tasks: "Tasks from Rahbar" };

let biz = new URLSearchParams(location.search).get("business") || "al-majeed-tyres";
let info = null, products = [], lines = [];

const api = async (path, opts = {}) => {
  const r = await fetch(`/api/erp/${biz}${path}`, { headers: { "Content-Type": "application/json" }, ...opts });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.detail || `Server replied ${r.status}`);
  return d;
};
const money = (v) => (v == null ? "–" : `${info.currency} ${Number(v).toLocaleString("en-US", { maximumFractionDigits: 0 })}`);
const branchName = (id) => (info.branches.find((b) => b.id === id) || {}).name_en || id;
const pname = (p) => `${p.brand} ${p.model}${p.variant ? " " + p.variant : ""}`;

function show(view) {
  if (!TITLES[view]) view = "overview";
  document.querySelectorAll("[data-panel]").forEach((s) => (s.hidden = s.dataset.panel !== view));
  document.querySelectorAll(".erp-side nav a").forEach((a) => a.classList.toggle("on", a.dataset.view === view));
  $("#title").textContent = TITLES[view];
  render(view);
}

async function load() {
  info = await api("/summary");
  products = await api("/products");
  $("#sub").textContent = `${info.name} · ${info.branches.map((b) => b.name_en).join(", ")}`;
  $("#chat-link").href = `/?business=${biz}`;
  const open = info.open_tasks;
  $("#task-count").textContent = open ? String(open) : "";
}

async function render(view) {
  await load();
  if (view === "overview") return renderOverview();
  if (view === "products") return renderProducts();
  if (view === "vouchers") return renderVouchers();
  if (view === "tasks") return renderTasks();
}

async function renderOverview() {
  const k = [["Products", info.products], ["Units in stock", info.units.toLocaleString()], ["Stock at cost", money(info.stock_value_cost)],
             ["Stock at sale rates", money(info.stock_value_sale)], ["Below reorder level", info.low_stock], ["Open Rahbar tasks", info.open_tasks]];
  const box = $("#kpis"); box.innerHTML = "";
  k.forEach(([l, v]) => { const d = el("div"); d.appendChild(el("small", "", l)); d.appendChild(el("b", "", String(v))); box.appendChild(d); });
  const low = products.filter((p) => p.total < p.reorder_level).slice(0, 8);
  const lb = $("#low"); lb.innerHTML = "";
  if (!low.length) lb.appendChild(el("p", "empty-l", "Everything is above its reorder level."));
  low.forEach((p) => { const r = el("div", "vrow"); r.appendChild(el("b", "", pname(p))); r.appendChild(el("small", "", `${p.total} in stock, reorder level ${p.reorder_level}`)); lb.appendChild(r); });
  renderVoucherList($("#latest"), (await api("/vouchers")).slice(0, 6));
}

function renderProducts() {
  const cats = [...new Set(products.map((p) => p.category))];
  const cs = $("#cat");
  if (cs.dataset.biz !== biz) {
    cs.innerHTML = "<option value=''>All categories</option>" + cats.map((c) => `<option>${c}</option>`).join("");
    cs.dataset.biz = biz;
  }
  const q = $("#q").value.trim().toLowerCase(), cat = cs.value;
  const rows = products.filter((p) => (!cat || p.category === cat) && (!q || pname(p).toLowerCase().includes(q) || p.id.toLowerCase().includes(q)));
  const t = $("#ptable"); t.innerHTML = "";
  const head = el("tr");
  ["Code", "Product", "Type", ...info.branches.map((b) => b.name_en), "Total", "Cost", "Sale rate"].forEach((h, i) =>
    head.appendChild(el("th", i >= 3 ? "num" : "", h)));
  const thead = el("thead"); thead.appendChild(head); t.appendChild(thead);
  const tb = el("tbody");
  rows.forEach((p) => {
    const tr = el("tr", p.total < p.reorder_level ? "low" : "");
    tr.appendChild(el("td", "code", p.id));
    tr.appendChild(el("td", "", `${p.brand} ${p.model}`));
    tr.appendChild(el("td", "", p.variant || p.category));
    info.branches.forEach((b) => tr.appendChild(el("td", "num", String(p.stock[b.id] || 0))));
    tr.appendChild(el("td", "num total", String(p.total)));
    tr.appendChild(el("td", "num", money(p.cost_rate)));
    const td = el("td", "num"); const wrap = el("div", "rate");
    const inp = el("input"); inp.type = "number"; inp.min = "1"; inp.step = "1"; inp.value = p.sale_rate ?? "";
    inp.setAttribute("aria-label", `Sale rate for ${pname(p)}`);
    const btn = el("button", "", "Save"); btn.type = "button";
    const note = el("span", "saved");
    btn.addEventListener("click", async () => {
      try {
        await api(`/products/${p.id}`, { method: "PATCH", body: JSON.stringify({ sale_rate: Number(inp.value) }) });
        p.sale_rate = Number(inp.value); note.textContent = "Saved";
      } catch (e) { note.textContent = e.message; note.style.color = "#b4231a"; }
      setTimeout(() => (note.textContent = ""), 2500);
    });
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") btn.click(); });
    wrap.append(note, inp, btn); td.appendChild(wrap); tr.appendChild(td);
    tb.appendChild(tr);
  });
  t.appendChild(tb);
}

function renderVoucherList(box, list) {
  box.innerHTML = "";
  if (!list.length) box.appendChild(el("p", "empty-l", "No vouchers yet."));
  list.forEach((v) => {
    const r = el("div", "vrow");
    const top = el("div"); top.appendChild(el("span", `tag ${v.type}`, v.type));
    top.append(`#${v.id} · ${branchName(v.branch_id)}${v.to_branch_id ? " to " + branchName(v.to_branch_id) : ""} · ${v.date}`);
    r.appendChild(top);
    r.appendChild(el("small", "", v.lines.map((l) => `${l.qty} × ${l.name}${l.rate ? " @ " + money(l.rate) : ""}`).join(", ")));
    box.appendChild(r);
  });
}

async function renderVouchers() {
  const opts = info.branches.map((b) => `<option value="${b.id}">${b.name_en}</option>`).join("");
  if ($("#vbranch").dataset.biz !== biz) {
    $("#vbranch").innerHTML = opts; $("#vto").innerHTML = opts; $("#vto").selectedIndex = 1;
    $("#vprod").innerHTML = products.map((p) => `<option value="${p.id}">${pname(p)} (${p.total} in stock)</option>`).join("");
    $("#vbranch").dataset.biz = biz; lines = []; drawLines();
  }
  renderVoucherList($("#vlist"), await api("/vouchers"));
}

function drawLines() {
  const ul = $("#vlines"); ul.innerHTML = "";
  if (!lines.length) ul.appendChild(el("li", "empty-l", "Add at least one product."));
  lines.forEach((l, i) => {
    const li = el("li"); li.append(`${l.qty} × ${pname(products.find((p) => p.id === l.product_id))}`);
    const x = el("button", "", "Remove"); x.type = "button"; x.addEventListener("click", () => { lines.splice(i, 1); drawLines(); });
    li.appendChild(x); ul.appendChild(li);
  });
}

$("#vtype").addEventListener("change", () => ($("#vto-wrap").hidden = $("#vtype").value !== "transfer"));
$("#vadd").addEventListener("click", () => { lines.push({ product_id: $("#vprod").value, qty: Number($("#vqty").value) || 1 }); drawLines(); });
$("#vform").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = $("#vmsg");
  if (!lines.length) { lines.push({ product_id: $("#vprod").value, qty: Number($("#vqty").value) || 1 }); }
  try {
    const type = $("#vtype").value;
    const r = await api("/vouchers", { method: "POST", body: JSON.stringify({ type, branch_id: $("#vbranch").value,
      to_branch_id: type === "transfer" ? $("#vto").value : null, note: $("#vnote").value, lines }) });
    msg.className = "erp-msg ok"; msg.textContent = `Voucher #${r.id} saved. Stock is updated, and Rahbar sees it now.`;
    lines = []; $("#vnote").value = ""; $("#vbranch").dataset.biz = ""; await renderVouchers();
  } catch (err) { msg.className = "erp-msg err"; msg.textContent = err.message; }
});

async function renderTasks() {
  const tasks = await api("/tasks");
  const t = $("#ttable"); t.innerHTML = "<thead><tr><th>Task</th><th>Created</th><th>Type</th><th>Title</th><th>Details</th><th>Language</th><th>Status</th><th></th></tr></thead>";
  const tb = el("tbody");
  if (!tasks.length) { const tr = el("tr"); const td = el("td", "empty-l", "No tasks yet. Ask Rahbar for a booking, or for stock at a branch that has none."); td.colSpan = 8; tr.appendChild(td); tb.appendChild(tr); }
  tasks.forEach((k) => {
    const tr = el("tr");
    [k.id, k.created].forEach((v) => tr.appendChild(el("td", "", v)));
    const ty = el("td"); ty.appendChild(el("span", `tag ${k.type === "transfer" ? "transfer" : "sale"}`, k.type === "transfer" ? "Transfer" : "Staff")); tr.appendChild(ty);
    tr.appendChild(el("td", "", k.title.charAt(0).toUpperCase() + k.title.slice(1)));
    const d = el("td", "", k.detail); d.dir = "auto"; tr.appendChild(d);
    tr.appendChild(el("td", "", { en: "English", ur: "Urdu", "ur-roman": "Roman Urdu", ar: "Arabic" }[k.language] || k.language));
    const st = el("td"); st.appendChild(el("span", `tag ${k.status}`, k.status === "open" ? "Open" : "Done")); tr.appendChild(st);
    const act = el("td");
    if (k.status === "open") {
      const b = el("button", "", "Mark done"); b.type = "button";
      b.addEventListener("click", async () => { await fetch(`/api/tasks/${k.id}/close?business=${biz}`, { method: "POST" }); renderTasks(); });
      act.appendChild(b);
    }
    tr.appendChild(act); tb.appendChild(tr);
  });
  t.appendChild(tb);
  await load();
}

$("#q").addEventListener("input", () => renderProducts());
$("#cat").addEventListener("change", () => renderProducts());
window.addEventListener("hashchange", () => show(location.hash.slice(1)));

(async function init() {
  const list = await (await fetch("/api/businesses")).json();
  const s = $("#biz");
  list.forEach((b) => { const o = el("option", "", `${b.name.en}, ${b.city}`); o.value = b.slug; s.appendChild(o); });
  s.value = biz;
  s.addEventListener("change", () => { biz = s.value; history.replaceState(null, "", `?business=${biz}${location.hash}`); show(location.hash.slice(1)); });
  show(location.hash.slice(1));
})();
