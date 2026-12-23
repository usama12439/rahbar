# Rahbar + TijarahOS: design brief

**One system for a multi-branch business: an ERP that runs the books, and an AI sales agent that works inside it**  
Usama Majeed · Beyond Data Challenge, NextGen2030 2.0

## The problem

My family runs a tyre business in Lahore: a head office that buys stock for every branch, and four shops that sell for cash and on credit (udhar). I build TijarahOS, the ERP for businesses like ours. All day, customers ask the same things: which tyre fits my car, is it at my branch, how much is it. The answers are in the books, but:

- **Customers can't reach the books**, and staff can't answer every message while serving at the counter.
- **Customers often don't know what fits**: a size like 195/65R15 means little to most drivers.
- **They write in different languages and scripts**: English, Urdu script, Roman Urdu and Arabic, often mixed.
- **Most "AI for shops" is a chatbot on top**: it can't see real stock, can't follow the shop's rules, and nothing it says reaches the books, so sales and demand get lost.

## Who it is for

- **Customers**, who want a quick, correct answer in their own language.
- **Owners and staff of multi-branch traders**, who need one set of books for the head office and every shop, and want help with customers without losing control of prices, stock or money.

## What I built: one system

**TijarahOS ERP** keeps the books. Every voucher (sale, purchase, return, stock transfer, cash and bank receipt or payment, expense) writes double-entry postings and stock moves. Stock is valued at moving average cost, so profit is real. The dashboard shows each branch's **position** (receivable + stock + cash + banks − payable), with sales, profit, low stock, ledgers, aging, cash book, users with rights per branch, and a user log.

**Rahbar** is the ERP's AI sales agent. For each message it decides which of its nine tools to call and answers only from what they return:

1. **Understand**: detect the language (letters such as ٹ and ے separate Urdu from Arabic; common words identify Roman Urdu) and work out the car, size and preferences.
2. **Find what fits** (`find_fit`): car to tyre sizes; the customer confirms.
3. **Read the books** (`search_products`, `compare_products`, `check_stock`, `get_prices`): items, specs, fixed sale rates and stock per branch from posted vouchers.
4. **Request, never act** (`request_transfer`, `place_order`, `handoff_to_staff`): a shop with no stock gets a transfer request from the head office; "I'll take 4" becomes a sale order; anything uncertain becomes a staff task.

**The loop:** requests land in the ERP's **AI inbox**. Staff approve a transfer, or post an order as a sales invoice (cash or udhar). Only then do stock, ledgers and the dashboard change, and the dashboard counts sales that came from chats.

**Rahbar is an ERP user, not a wrapper.** It has its own login with six rights (read items, stock and rates; request orders, transfers and tasks). The ERP refuses everything else, including posting vouchers, changing rates, seeing cost prices and reading ledgers, and logs each attempt. Two engines share the same tools and rights: Google Gemini with function calling, and an offline planner that needs no API key; if Gemini fails or breaks a rule, Rahbar falls back. The same agent also serves a phone shop in Jeddah on a different ERP through a connector. Python, FastAPI, SQLite, a web ERP and a customer chat, and 46 automated tests.

## The data

All data is invented, as the rules require. A seed script runs about three months of trading for Al Majeed Traders and its four shops through the ERP's own voucher code: 82 tyres from 7 invented brands, invented customers, suppliers, bank accounts and fixed sale rates, and over 2,000 vouchers. The trial balance is exactly zero and no stock goes negative (both are tested). The branch structure follows my family's business; none of its real figures or records are used. Fitment tables are illustrative.

## Responsible AI: risks and safeguards

| Risk | Safeguard |
|---|---|
| The model invents a price | Rahbar quotes only the ERP's fixed rates. Any amount in a reply that the ERP didn't return that turn is blocked, and the rule-based answer is used. Discounts go to staff. |
| The agent changes the books | It can't. The ERP checks its rights on every call; it can only request. Staff approve every order and transfer, and every request is in the user log. |
| Internal data leaks to customers | Rahbar has no right to cost prices, profit or ledgers, and refuses when asked. |
| Wrong fit, for example an unsafe tyre size | Sizes are presented as usual fits, and the customer always confirms. |
| Personal data exposure | Phone numbers, ID numbers and number plates are removed before anything is logged; Rahbar asks customers not to share contact details in chat. |
| Confident wrong answers | When unsure, Rahbar creates a staff task instead of guessing; off-topic requests are declined. |
| Unequal service across languages | All four languages use the same tools and rules, and tests cover each one. |

## Impact

- **Customers** get an instant, correct answer at any hour, in their own language.
- **Shops** sell more and lose less: chats become orders and transfers in the books, and items customers asked for but couldn't buy become purchase decisions.
- **Owners** see every branch's position and profit in one place, and stay in control of what the AI does.
- **Wider:** small traders in Pakistan and Saudi Arabia get an ERP and an AI salesperson as one product, without a custom build, in line with Vision 2030's focus on digitally enabling small businesses.

**Next steps:** a pilot on my family's live books, WhatsApp and Urdu voice (a voice prototype exists), and more connectors for other ERPs.
