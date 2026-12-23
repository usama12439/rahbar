const $ = (s) => document.querySelector(s);
const log = $("#log");
const input = $("#chat-input");
const session = (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2)).slice(0, 12);

const TOOL_NAMES = {
  find_vehicle_size: "Checked fitment",
  search_tyres: "Searched stock",
  compare_tyres: "Compared tyres",
  check_stock: "Checked branches",
  shop_info: "Read shop details",
  handoff_to_staff: "Sent to staff",
};
const LANG_NAMES = { en: "English", ur: "Urdu", "ur-roman": "Roman Urdu", ar: "Arabic" };
const SUGGESTIONS = [
  { text: "I need tyres for my Corolla", lang: "en" },
  { text: "میری سوک کے لیے سستے ٹائر دکھائیں", lang: "ur" },
  { text: "Kaunsa behtar hai?", lang: "en" },
  { text: "أحتاج إطارات لسيارة هايلكس للصحراء", lang: "ar" },
  { text: "How much is it?", lang: "en" },
];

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
  const grip = { A: 100, B: 80, C: 60, D: 40, E: 20 };
  cards.slice(0, 4).forEach((c) => {
    const card = el("div", "tcard");
    card.appendChild(el("b", "", `${c.brand} ${c.model}`));
    card.appendChild(el("div", "meta", `${c.size} · ${c.tier} · ${c.origin}`));
    const bars = [
      ["Tread life", Math.min(100, (c.treadwear / 600) * 100)],
      ["Wet grip", grip[c.wet_grip]],
      ["Quietness", Math.max(10, (76 - c.noise_db) * 10)],
    ];
    bars.forEach(([label, v]) => {
      const b = el("div", "bar");
      b.appendChild(el("span", "", label));
      const i = el("i"); i.style.setProperty("--v", `${v}%`); b.appendChild(i);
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
  if (!text) return;
  addMessage(text, "user");
  input.value = "";
  const typing = el("div", "typing"); typing.innerHTML = "<i></i><i></i><i></i>";
  log.appendChild(typing); log.scrollTop = log.scrollHeight;
  try {
    const r = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ session, message: text }) });
    if (!r.ok) throw new Error(`Server replied ${r.status}`);
    const d = await r.json();
    await new Promise((res) => setTimeout(res, 450));
    typing.remove();
    addTrace(d.tools);
    const m = addMessage(d.text, "agent", d.language);
    if (d.handoff) m.classList.add("handoff");
    addCards(d.cards);
    // Keep the customer's question and the start of the answer in view.
    let q = m.previousElementSibling;
    while (q && !q.classList.contains("user")) q = q.previousElementSibling;
    log.scrollTop = Math.max(0, (q || m).offsetTop - log.offsetTop - 12);
    refreshInsights();
  } catch (e) {
    typing.remove();
    addMessage(`Couldn't reach the assistant. Check that the server is running, then send again. (${e.message})`, "agent");
  }
}

$("#composer").addEventListener("submit", (e) => { e.preventDefault(); send(input.value); });
$("#cta-try").addEventListener("click", (e) => { e.preventDefault(); input.focus(); });

SUGGESTIONS.forEach((s) => {
  const b = el("button", "", s.text);
  b.type = "button"; b.lang = s.lang; b.dir = "auto";
  b.addEventListener("click", () => send(s.text));
  $("#chips").appendChild(b);
});

addMessage("Hi, I'm Rahbar, the assistant at Al Majeed Tyres. Tell me your car or the size on your current tyre. You can write in English, اردو, Roman Urdu or العربية.", "agent", "en");

/* ---------- owner dashboard */
async function refreshInsights() {
  try {
    const d = await (await fetch("/api/insights")).json();
    $("#k-conv").textContent = d.conversations;
    $("#k-msg").textContent = d.messages;
    $("#k-auto").textContent = d.messages ? `${Math.round((d.answered_by_agent / d.messages) * 100)}%` : "0%";
    const open = d.handoffs.filter((h) => h.status === "open");
    $("#k-open").textContent = open.length;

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

    const tk = $("#tickets"); tk.innerHTML = "";
    if (!d.handoffs.length) { tk.appendChild(el("p", "empty", "No handoffs yet. Ask the assistant for a price to create one.")); return; }
    const t = el("table", "tickets");
    t.innerHTML = "<thead><tr><th>Ticket</th><th>Reason</th><th>Customer asked</th><th>Status</th><th></th></tr></thead>";
    const tb = el("tbody");
    d.handoffs.slice(0, 6).forEach((h) => {
      const tr = el("tr");
      tr.appendChild(el("td", "", h.id));
      tr.appendChild(el("td", "", h.reason));
      const s = el("td", "sum", h.summary); s.dir = "auto"; s.title = h.summary; tr.appendChild(s);
      const st = el("td"); st.appendChild(el("span", `pill ${h.status}`, h.status === "open" ? "Open" : "Closed")); tr.appendChild(st);
      const act = el("td");
      if (h.status === "open") {
        const b = el("button", "", "Close");
        b.addEventListener("click", async () => { await fetch(`/api/handoffs/${h.id}/close`, { method: "POST" }); refreshInsights(); });
        act.appendChild(b);
      }
      tr.appendChild(act);
      tb.appendChild(tr);
    });
    t.appendChild(tb); tk.appendChild(t);
  } catch { /* dashboard is optional */ }
}

fetch("/api/meta").then((r) => r.json()).then((m) => {
  $("#engine").textContent = m.engine === "gemini" ? "Gemini engine" : "Offline engine";
}).catch(() => {});
refreshInsights();
