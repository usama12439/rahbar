const $ = (s) => document.querySelector(s);
const log = $("#log");
const input = $("#chat-input");
const newSession = () => (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2)).slice(0, 12);

const TOOL_NAMES = {
  find_fit: "Checked what fits",
  search_products: "Searched ERP stock",
  compare_products: "Compared products",
  check_stock: "Checked branch stock",
  request_transfer: "Created transfer task",
  get_prices: "Read ERP prices",
  business_info: "Read shop details",
  handoff_to_staff: "Created task for staff",
};
const LANG_NAMES = { en: "English", ur: "Urdu", "ur-roman": "Roman Urdu", ar: "Arabic" };
const GRADE = { A: 100, B: 80, C: 60, D: 40, E: 20 };
const SPEC_LABELS = {
  treadwear: ["Tread life", (v) => v / 6], wet_grip: ["Wet grip", (v) => GRADE[v]], noise_db: ["Quietness", (v) => (76 - v) * 10],
  power_w: ["Power", (v) => (v / 60) * 100], battery_h: ["Battery", (v) => (v / 10) * 100], capacity_mah: ["Capacity", (v) => v / 200],
  drop_m: ["Drop protection", (v) => (v / 3) * 100], warranty_months: ["Warranty", (v) => (v / 18) * 100],
};

let businesses = [];
let current = null;
const sessions = {};

function htmlLang(l) { return l === "ur" ? "ur" : l === "ar" ? "ar" : "en"; }
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

function addMessage(text, who, lang) {
  const m = el("div", `msg ${who}`, text);
  m.dir = lang === "ur" || lang === "ar" ? "rtl" : "auto";
  if (lang) m.lang = htmlLang(lang);
  log.appendChild(m);
  log.scrollTop = log.scrollHeight;
  return m;
}

function addTrace(tools) {
  if (!tools.length) return;
  const t = el("div", "trace");
  [...new Set(tools.map((x) => x.name))].forEach((n) => t.appendChild(el("span", "", TOOL_NAMES[n] || n)));
  log.appendChild(t);
}

function addCards(cards) {
  if (!cards || !cards.length) return;
  const wrap = el("div", "cards");
  cards.slice(0, 4).forEach((c) => {
    const card = el("div", "tcard");
    const title = el("b", "", `${c.brand} ${c.model}`);
    if (c.price != null) title.appendChild(el("span", "price", `${c.currency} ${Number(c.price).toLocaleString("en-US")}`));
    card.appendChild(title);
    card.appendChild(el("div", "meta", [c.variant, c.tier, c.origin].filter(Boolean).join(" · ")));
    Object.entries(c.specs).slice(0, 3).forEach(([k, v]) => {
      const spec = SPEC_LABELS[k];
      if (!spec) return;
      const b = el("div", "bar");
      b.appendChild(el("span", "", spec[0]));
      const i = el("i"); i.style.setProperty("--v", `${Math.max(8, Math.min(100, spec[1](v)))}%`); b.appendChild(i);
      card.appendChild(b);
    });
    const s = el("div", c.in_stock_total ? "stock-ok" : "", c.in_stock_total ? `${c.in_stock_total} in stock` : "Out of stock");
    s.style.marginTop = "6px";
    card.appendChild(s);
    wrap.appendChild(card);
  });
  log.appendChild(wrap);
}

async function send(text) {
  text = text.trim();
  if (!text || !current) return;
  addMessage(text, "user");
  input.value = "";
  const typing = el("div", "typing"); typing.innerHTML = "<i></i><i></i><i></i>";
  log.appendChild(typing); log.scrollTop = log.scrollHeight;
  try {
    const r = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ business: current.slug, session: sessions[current.slug], message: text }) });
    if (!r.ok) throw new Error(`Server replied ${r.status}`);
    const d = await r.json();
    await new Promise((res) => setTimeout(res, 450));
    typing.remove();
    addTrace(d.tools);
    const m = addMessage(d.text, "agent", d.language);
    if (d.handoff) m.classList.add("handoff");
    addCards(d.cards);
    let q = m.previousElementSibling;
    while (q && !q.classList.contains("user")) q = q.previousElementSibling;
    log.scrollTop = Math.max(0, (q || m).offsetTop - log.offsetTop - 12);
    refreshInsights();
  } catch (e) {
    typing.remove();
    addMessage(`Couldn't reach the assistant. Check that the server is running, then send again. (${e.message})`, "agent");
  }
}

function selectBusiness(slug) {
  current = businesses.find((b) => b.slug === slug) || businesses[0];
  sessions[current.slug] = sessions[current.slug] || newSession();
  document.querySelectorAll("#switch button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.slug === current.slug)));
  $("#biz-name").textContent = current.name.en;
  $("#biz-line").textContent = `Connected to ${current.erp} · ${current.products} products, ${current.branches.length} branches`;
  $("#dash-biz").textContent = current.name.en;
  input.placeholder = current.slug === "noor-mobile" ? "Type your phone and what you need…" : "Type your car or tyre size…";
  log.innerHTML = "";
  addMessage(`Hi, I'm Rahbar at ${current.name.en}. ${current.greeting.en} You can write in English, اردو, Roman Urdu or العربية.`, "agent", "en");
  const chips = $("#chips"); chips.innerHTML = "";
  current.chips.forEach((s) => {
    const b = el("button", "", s.text);
    b.type = "button"; b.lang = s.lang; b.dir = "auto";
    b.addEventListener("click", () => send(s.text));
    chips.appendChild(b);
  });
  refreshInsights();
}

$("#composer").addEventListener("submit", (e) => { e.preventDefault(); send(input.value); });
$("#cta-try").addEventListener("click", (e) => { e.preventDefault(); input.focus(); });

/* ---------- owner dashboard */
async function refreshInsights() {
  if (!current) return;
  try {
    const d = await (await fetch(`/api/insights?business=${current.slug}`)).json();
    $("#k-conv").textContent = d.conversations;
    $("#k-msg").textContent = d.messages;
    $("#k-auto").textContent = d.messages ? `${Math.round((d.answered_by_agent / d.messages) * 100)}%` : "0%";
    $("#k-open").textContent = d.tasks.filter((t) => t.status === "open").length;

    const lb = $("#langbars"); lb.innerHTML = "";
    const total = Object.values(d.languages).reduce((a, b) => a + b, 0) || 1;
    ["en", "ur", "ur-roman", "ar"].forEach((k) => {
      const n = d.languages[k] || 0;
      const row = el("div", "lbar");
      row.appendChild(el("span", "", LANG_NAMES[k]));
      const i = el("i"); i.style.setProperty("--v", `${(n / total) * 100}%`); row.appendChild(i);
      row.appendChild(el("span", "", String(n)));
      lb.appendChild(row);
    });

    const ro = $("#reorder"); ro.innerHTML = "";
    if (!d.reorder.length) ro.appendChild(el("p", "empty", "Nothing missing yet. Ask for a size or item the shop doesn't stock."));
    d.reorder.slice(0, 4).forEach((r) => {
      const row = el("div", "reo");
      const what = [r.query_key, r.category].filter(Boolean).join(" ") || "item";
      const left = el("span"); left.appendChild(el("b", "", what)); left.append(` asked ${r.asks}× with none in stock`);
      row.appendChild(left); row.appendChild(el("span", "", "Reorder"));
      ro.appendChild(row);
    });

    const tk = $("#tickets"); tk.innerHTML = "";
    if (!d.tasks.length) { tk.appendChild(el("p", "empty", "No tasks yet. Ask about a price, a booking, or stock at another branch.")); return; }
    const t = el("table", "tickets");
    t.innerHTML = "<thead><tr><th>Task</th><th>Type</th><th>Details</th><th>Status</th><th></th></tr></thead>";
    const tb = el("tbody");
    d.tasks.slice(0, 6).forEach((h) => {
      const tr = el("tr");
      tr.appendChild(el("td", "", h.id));
      const ty = el("td"); ty.appendChild(el("span", `pill ${h.type}`, h.type === "transfer" ? "Transfer" : "Staff")); tr.appendChild(ty);
      const cap = (x) => x.charAt(0).toUpperCase() + x.slice(1);
      const s = el("td", "sum", h.type === "transfer" ? h.title : `${cap(h.title)}: ${h.detail}`); s.dir = "auto"; s.title = s.textContent; tr.appendChild(s);
      const st = el("td"); st.appendChild(el("span", `pill ${h.status}`, h.status === "open" ? "Open" : "Done")); tr.appendChild(st);
      const act = el("td");
      if (h.status === "open") {
        const b = el("button", "", "Mark done");
        b.addEventListener("click", async () => { await fetch(`/api/tasks/${h.id}/close?business=${current.slug}`, { method: "POST" }); refreshInsights(); });
        act.appendChild(b);
      }
      tr.appendChild(act);
      tb.appendChild(tr);
    });
    t.appendChild(tb); tk.appendChild(t);
  } catch { /* dashboard is optional */ }
}

async function init() {
  try {
    const [m, list] = await Promise.all([fetch("/api/meta").then((r) => r.json()), fetch("/api/businesses").then((r) => r.json())]);
    $("#engine").textContent = m.engine === "gemini" ? "Gemini engine" : "Offline engine";
    businesses = list;
    const sw = $("#switch");
    list.forEach((b) => {
      const btn = el("button", "", b.name.en);
      btn.type = "button"; btn.setAttribute("role", "tab"); btn.dataset.slug = b.slug;
      btn.appendChild(el("small", "", `${b.industry.en}, ${b.city}`));
      btn.addEventListener("click", () => selectBusiness(b.slug));
      sw.appendChild(btn);
    });
    selectBusiness(new URLSearchParams(location.search).get("business") || list[0].slug);
  } catch (e) {
    addMessage("Couldn't load the demo businesses. Check that the server is running, then reload the page.", "agent");
  }
}
init();
