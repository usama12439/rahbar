# Rahbar

**An AI sales agent that connects to a business's ERP and answers customers in English, Urdu, Roman Urdu and Arabic.**

Rahbar (رہبر, "guide") reads live products, stock per branch and, where the owner allows it, prices from the ERP. It finds what fits the customer's car or phone, compares products, checks every branch, and writes back into the ERP: branch transfer requests, tasks for staff, and demand for items the shop doesn't stock. The same agent works for any retailer; each business only needs a profile and an ERP connector.

Built by Usama Majeed for the Beyond Data Challenge at NextGen2030 2.0 (Jeddah, January 2027).

![Rahbar web app](docs/screenshot.png)

▶ **Demo video (2:42):** [docs/rahbar-demo.mp4](docs/rahbar-demo.mp4) · **Design brief:** [docs/design-brief.pdf](docs/design-brief.pdf)

## Why

My family runs a multi-branch tyre business in Lahore, and I build TijarahOS, an ERP for traders like them. Customers ask the same things all day: what fits my car, which one is better, is it at my branch. The answers are already in the ERP, but the ERP can't talk to customers, and staff can't answer every call while serving at the counter. Rahbar connects the two.

## Two demo businesses, one agent

| | Al Majeed Tyres, Lahore | Noor Mobile, Jeddah |
|---|---|---|
| Sells | Tyres | Phone accessories |
| Customers write in | English, Urdu, Roman Urdu, Arabic | Arabic, English, Urdu |
| "What fits?" | Car → tyre sizes | Phone → compatible cases, chargers, cables |
| Prices | Not shared: sale rates aren't fixed in the ERP, so price questions become staff tasks | Shared: shelf prices come straight from the ERP |
| Branches | Head Office, City Branch, Highway Branch | Main Store, Mall Kiosk, North Branch |

## What the agent can do

| Customer asks | Rahbar does | Tool |
|---|---|---|
| "Tyres for my Corolla" / "charger for iPhone 15" | Finds the sizes or compatible items, asks the customer to confirm | `find_fit` |
| "Show me cheap Chinese tyres" | Searches the ERP catalogue by fit, category, tier, origin and use | `search_products` |
| "Which one is better?" | Compares the specs the business cares about | `compare_products` |
| "Which branch has it?" | Reads stock per branch, calculated from ERP vouchers | `check_stock` |
| "Is it at the Highway Branch?" (it isn't) | Creates a transfer task in the ERP from the branch that has it | `request_transfer` |
| "How much is it?" | Quotes ERP prices if the owner allows it, otherwise creates a staff task | `get_prices` |
| "When are you open?" | Reads shop details | `business_info` |
| Bookings, complaints, anything uncertain | Creates a task for staff in the ERP | `handoff_to_staff` |

Every search is also logged as demand, so the owner sees what customers asked for but couldn't buy.

## How it works

```
customer message
   │
   ├─ language detection (English, Urdu script, Roman Urdu, Arabic)
   ├─ guardrails (prices, bookings, off-topic)          ← enforced in code
   │
   ├─ agent engine plans tool calls
   │     • Gemini engine: Google Gemini with function calling
   │     • Offline engine: deterministic planner, no API key needed
   │
   ├─ ERP connector ─────────────► TijarahOS
   │     reads: products, stock per branch (from vouchers), prices
   │     writes: staff tasks, transfer requests, demand
   │
   ├─ reply check: any price not returned by the ERP is blocked
   └─ log (personal data removed) → owner dashboard
```

The ERP layer is an interface (`rahbar/erp/__init__.py`). This repository ships `TijarahOSDemo`, a local database shaped like TijarahOS in which stock is calculated from purchase, transfer and sale vouchers, the way the real ERP works. Connecting another ERP means implementing the same eight methods.

## Run it

Requires Python 3.10+.

```bash
git clone https://github.com/usama12439/rahbar.git
cd rahbar
pip install -r requirements.txt
uvicorn rahbar.server:app --port 8000
```

Open http://localhost:8000 and switch between the two businesses above the chat. It runs in offline mode with no setup; the demo ERP databases are created on first start (rebuild them any time with `python scripts/seed_erp.py`).

To use Gemini as the reasoning engine:

```bash
cp .env.example .env          # then put your key in .env
export GEMINI_API_KEY=your-key
uvicorn rahbar.server:app --port 8000
```

With Docker: `docker build -t rahbar . && docker run -p 8000:8000 rahbar`

Run the tests: `pytest` (26 tests: languages, both businesses, every tool, the ERP stock and tasks, price rules, and both engines).

## Add your own business

1. Create `rahbar/businesses/<your-shop>/profile.json`: names, hours, price policy, categories, specs to compare, and wording in each language. Copy one of the two examples.
2. Add `fitment.json`: what fits what (vehicles to sizes, devices to accessories).
3. Point the connector at your ERP (`rahbar/erp/__init__.py`).

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/chat` | `{"business": "...", "session": "...", "message": "..."}` → reply, language, tools used, product cards, task id |
| GET | `/api/businesses` | The businesses Rahbar serves |
| GET | `/api/insights?business=...` | Conversations, languages, ERP tasks, demand and reorder signals |
| POST | `/api/tasks/{id}/close?business=...` | Mark an ERP task done |
| GET | `/docs` | Interactive API documentation |

## Project layout

```
rahbar/
  agent.py           planner, Gemini engine, fallback
  tools.py           the eight tools the agent can call
  business.py        loads business profiles
  businesses/        one folder per business (profile + fitment)
  erp/               ERP connector interface and the TijarahOS demo database
  guardrails.py      price, booking and off-topic rules, personal-data removal
  lang.py            language detection
  responses.py       reply text in four languages (offline engine)
  server.py          FastAPI app
web/                 website, chat and owner dashboard
tests/               pytest suite
docs/                design brief, declaration, demo video
scripts/             rebuild the demo ERP databases
```

## Data

All data is synthetic. Both businesses, every brand, product, stock voucher and price were invented for this demo (`rahbar/erp/demo_seed.py`). The fitment tables are illustrative, which is why Rahbar always asks customers to confirm their size or model. No real customer or business data is used. See [docs/DECLARATION.md](docs/DECLARATION.md).

## License

MIT
