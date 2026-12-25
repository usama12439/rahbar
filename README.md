# Rahbar + TijarahOS

**One system for a multi-branch business: an ERP that runs the books, and an AI sales agent that works inside it.**

- **TijarahOS ERP** keeps the books for a head office and its shops: sales, purchases, stock transfers, cash, bank and expenses, with double-entry ledgers, udhar (credit), stock at average cost, real profit, users, rights and a user log.
- **Rahbar** (رہبر, "guide") is the ERP's AI sales agent. It answers customers in English, Urdu, Roman Urdu and Arabic from the live books, and sends orders and stock transfers back into the ERP as requests that staff approve.

Rahbar is not a chatbot bolted onto someone else's database. It is a **user of the ERP with its own limited rights**: it can read items, stock and sale rates and it can *request*; it cannot post vouchers, change rates, see cost prices or read ledgers. A customer's chat becomes a request in the AI inbox, staff approve it, and stock, ledgers and the owner's dashboard update.

Built by Usama Majeed for the Beyond Data Challenge at NextGen2030 2.0 (Jeddah, January 2027).

▶ **Try it live, no install:** [claude.ai/artifact/15jtMYsoSZmpi2JFgJCYXC](https://claude.ai/artifact/15jtMYsoSZmpi2JFgJCYXC) (the real Python code running in your browser, with the customer chat and the ERP side by side)

▶ **Demo video (2:59):** [docs/rahbar-demo.mp4](docs/rahbar-demo.mp4) ([subtitles](docs/rahbar-demo.srt)) · **Design brief:** [docs/design-brief.pdf](docs/design-brief.pdf)

![TijarahOS ERP, Al Majeed Traders edition](docs/erp-screenshot.png)

| Smart actions | Ask your books |
|---|---|
| ![Smart actions](docs/smart-actions.png) | ![Ask your books](docs/ask-your-books.png) |

## Why

My family runs a tyre business in Lahore: a head office that buys stock for every branch, and four shops that sell for cash and on credit. I build TijarahOS, the ERP for businesses like ours. Customers ask the same things all day: which tyre fits my car, is it in stock at my branch, how much is it. The answers are already in the books, but customers can't reach them and staff can't answer every message while serving at the counter. So I built the ERP and the agent as one system.

## The loop, end to end

1. The owner sets a fixed sale rate in **Items and rates**.
2. A customer asks Rahbar for tyres for a Corolla. Rahbar finds the sizes and reads live stock and today's rates from the ERP.
3. The tyre isn't at the customer's shop, so Rahbar sends a **transfer request** from the head office.
4. The customer says "I'll take 4". Rahbar sends a **sale order** at the owner's rate. Nothing is charged and no stock moves.
5. Staff open the **AI inbox**, approve the transfer and post the order as a **sales invoice**. Stock moves, cash and ledgers update, and the dashboard shows the sale that came from the chat.
6. Every request, and every attempt outside Rahbar's rights, is in the **user log**.
7. What customers asked for and couldn't get flows back into **Smart actions**: the next purchase order is sized from sales speed *and* chat demand.

## What other ERPs and bots don't do

I looked at what leading systems offer (Odoo and Zoho Inventory for demand-based reorder points and transfers, NetSuite/Acumatica-style AI assistants and anomaly detection, and Pakistani khata apps like Udhaar Book and DigiKhata for WhatsApp udhar reminders) and put the useful parts into one system, plus things none of them join up:

| Feature | What it does | Why it's different |
|---|---|---|
| **Chat-to-purchase loop** | Sizes customers asked Rahbar for (in stock or not) feed the reorder plan; sizes nobody carries are flagged with an estimated lost-sales value | ERPs forecast from sales only, so demand you never served is invisible to them |
| **Smart actions** | Reorder (sales/day × lead time + safety, never below reorder level, sets of 4), shop-to-shop rebalancing of idle stock, udhar recovery ranked by risk | Every suggestion is a voucher staff approve: nothing posts itself |
| **Udhar reminders in the customer's language** | Ready messages in Roman Urdu, Urdu or English, sent from the owner's own WhatsApp, logged in the user log | Khata apps remind; they don't know which bills are past the credit period in a multi-branch ledger |
| **Today's brief** | Sales below cost, big discounts, unusual expenses, stock-outs customers asked about, and what the ERP refused the AI | Anomaly checks on the real postings, each linked to its voucher |
| **Ask your books** | The owner asks in English, Urdu, Roman Urdu or Arabic ("Is mahine Tyre Track ka munafa?") and gets the figure, a table and the report it came from; works offline, voice input where the browser allows | The ERP does the sums; no model sees or invents a number |
| **Command palette** | Ctrl+K to jump to any screen or ask a question | |

## The ERP (`/erp`)

Modelled on the portal the Al Majeed group uses, with invented data: Al Majeed Traders (head office and warehouse) plus Tyre Track, Daniyal Tyres, Al Majeed Tyres and Bin Ibrahim Tyres.

| Area | What it does |
|---|---|
| Ask your books | Questions in English, Urdu, Roman Urdu or Arabic answered from the ledger, with the source report |
| Smart actions | Reorder, rebalance, udhar recovery with WhatsApp reminders, approval queue, everything the daily brief found |
| Dashboard | **Today's brief**, **Your position** per branch = receivable + stock + cash + banks − payable; sales for 30 days; profit this month; low stock; what Rahbar is waiting on |
| Sales | Sales invoice (cash or udhar), sales vouchers, customer ledger, aging |
| Purchase | Purchase invoice at the rate actually paid, supplier ledger |
| Inventory | Stock transfer (head office → shop, at average cost), stock report per branch, items and fixed sale rates |
| Financial | Cash and bank receipts and payments, expenses by head, cash book, profit and loss by branch |
| Rahbar AI agent | AI inbox (approve or reject orders and transfers), tasks and missed demand, conversations (personal data removed), agent rights |
| Admin | Users and rights per branch, user log |

How the books work: every posted voucher writes **double-entry postings** and **stock moves**; stock is valued at **moving average cost**, so cost of goods and profit are real; a shop that receives stock owes the head office for it, and that balance cancels out in the group total. The seed builds about three months of trading through the same voucher code staff use, and the trial balance is exactly zero. Voucher numbers run in one series per type across the group, and dates show as day/month/year.

## The agent

| Customer asks | Rahbar does | Tool |
|---|---|---|
| "Tyres for my Corolla" / "charger for iPhone 15" | Finds the sizes or compatible items, asks the customer to confirm | `find_fit` |
| "Show me cheap Chinese tyres" | Searches the ERP's items by fit, tier, origin and use | `search_products` |
| "Which one is better?" | Compares tread life, grip, noise and warranty from the item records | `compare_products` |
| "Which branch has it?" | Reads stock per branch, calculated from posted vouchers | `check_stock` |
| "Is it at Al Majeed Tyres?" (it isn't) | Sends a transfer request from the branch that has it | `request_transfer` |
| "I'll take 4" | Sends a sale order to the ERP for staff to confirm | `place_order` |
| "How much is it?" | Quotes the ERP's fixed sale rates | `get_prices` |
| "Where is Tyre Track?" | Reads shop details | `business_info` |
| Discounts, bookings, anything uncertain | Creates a task for staff instead of guessing | `handoff_to_staff` |

**Rights, enforced by the ERP on every call:** read items, read stock, read rates, request order, request transfer, create task. Blocked: post vouchers, change rates, see costs, read ledgers, manage users.

**Safeguards in code:** a reply can only contain amounts the ERP returned that turn; cost prices and profit are refused; discounts go to staff; phone numbers, ID numbers and number plates are removed before anything is logged, and Rahbar asks customers not to share contact details in chat.

Two engines share the same tools, data and rules: **Google Gemini** with function calling (set `GEMINI_API_KEY`), or a **deterministic offline planner** that needs no key. If the model fails or breaks a rule, Rahbar falls back to the offline planner.

```
customer ─► language detection ─► guardrails ─► agent (Gemini or offline)
                                                   │  9 tools, checked against Rahbar's ERP rights
                                                   ▼
                     TijarahOS ERP: items, stock moves, rates  ◄── reads
                                    AI inbox: orders, transfers, tasks ◄── requests
                                                   │
                              staff approve ─► sales invoice / transfer ─► postings, stock, dashboard
```

Rahbar talks to the ERP through a small connector interface (`rahbar/erp/__init__.py`). The demo also runs a second business, **Noor Mobile** in Jeddah (phone accessories, Arabic), on a light connector database, to show the same agent working with another ERP.

## Run it

The quickest way is the [live demo](https://claude.ai/artifact/15jtMYsoSZmpi2JFgJCYXC): the same code runs in the browser through Pyodide (`rahbar/webapi.py` replaces the web server there), offline engine only. To run it yourself you need Python 3.10+.

```bash
git clone https://github.com/usama12439/rahbar.git
cd rahbar
pip install -r requirements.txt
uvicorn rahbar.server:app --port 8000
```

- http://localhost:8000 — the customer site and chat (switch businesses above the chat)
- http://localhost:8000/erp — the TijarahOS ERP

The demo books are built on first start (a few seconds). Rebuild them any time with `python scripts/seed_erp.py`. Offline mode needs no setup. To use Gemini:

```bash
export GEMINI_API_KEY=your-key
uvicorn rahbar.server:app --port 8000
```

With Docker: `docker build -t rahbar . && docker run -p 8000:8000 rahbar`

Tests: `pytest` (62 tests: smart actions and the daily brief, ask-your-books answers matching the reports, double-entry balance, stock never negative, the position formula, cash and credit sales, invalid vouchers, the agent's rights, approvals, profit at average cost, all four languages, every tool, price rules and both engines).

The ERP has no login so judges can try it; it acts as the Owner. A real deployment puts it behind sign-in with the users and rights shown in **Users and rights**.

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/chat` | `{"business", "session", "message"}` → reply, language, tools used, product cards, request id |
| GET | `/api/books/dashboard?branch=` | Position per branch, sales, profit, low stock, AI summary |
| GET/PATCH | `/api/books/items[/{id}]` | Items with stock per branch; set a fixed sale rate |
| GET/POST | `/api/books/vouchers` | List or post any voucher type |
| GET | `/api/books/inbox` | Rahbar's requests, tasks, missed demand, conversations |
| POST | `/api/books/inbox/{id}/approve` · `/reject` | Turn a request into a posted voucher, or reject it |
| GET | `/api/books/ledger`, `/profit`, `/cashbook`, `/aging`, `/stock` | Reports |
| GET | `/api/books/users`, `/userlog` | Users, rights and the user log |
| GET | `/api/books/smart` | Daily brief, reorder, rebalance, udhar recovery, lost sales, approval queue |
| POST | `/api/books/smart/reorder` · `/transfer` · `/remind` | Make a purchase order or transfer for approval; log a reminder |
| POST | `/api/books/ask` | `{"q"}` → answer, figures, table and source report (owner rights) |
| GET | `/docs` | Interactive API documentation |

## Project layout

```
rahbar/
  erp/tijarah.py       the TijarahOS ERP: vouchers, postings, stock, reports, rights, AI inbox
  erp/tijarah_seed.py  three months of invented books for Al Majeed Traders
  erp/insights.py      smart actions and the daily brief, computed from the books
  erp/ask.py           "Ask your books": owner questions in English, Urdu, Roman Urdu, Arabic
  erp/__init__.py      connector interface and the light connector for other ERPs
  agent.py             planner, Gemini engine, fallback
  tools.py             the nine tools the agent can call
  guardrails.py        price rules, personal-data removal
  lang.py              language detection
  responses.py         reply text in four languages
  businesses/          one folder per business (profile and fitment table)
  server.py            FastAPI app
  webapi.py            the same API without a server, for the in-browser live demo
web/erp/               the ERP web app
web/                   customer site and chat
tests/                 pytest suite
docs/                  design brief, declaration, demo video
```

## Data

All data is invented: the businesses' books, customers, suppliers, brands, products, rates and every voucher (`rahbar/erp/tijarah_seed.py`, `rahbar/erp/demo_seed.py`). The branch names follow the Al Majeed group's structure, but no real figures, customers or records are used. Fitment tables are illustrative, which is why Rahbar asks customers to confirm their size. See [docs/DECLARATION.md](docs/DECLARATION.md).

## License

MIT
