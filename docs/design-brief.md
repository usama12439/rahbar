# Rahbar: design brief

**An AI sales agent that connects to a business's ERP and answers customers in English, Urdu, Roman Urdu and Arabic**  
Usama Majeed · Beyond Data Challenge, NextGen2030 2.0

## The problem

Retail shops in Pakistan and the Gulf answer the same questions all day: what fits my car or my phone, which one is better, is it at my branch. My family runs a multi-branch tyre business in Lahore, and I build TijarahOS, an ERP for traders like them. The answers to those questions are already in the ERP, but:

- **The ERP can't talk to customers**, and staff can't answer every call while serving at the counter.
- **Customers often don't know what fits**: a tyre size like 195/65R15, or which charger suits their phone.
- **They write in different languages and scripts**: English, Urdu script, Roman Urdu and Arabic, often mixed.
- **Demand gets lost.** When a customer asks for something the shop doesn't have, nobody records it.

## Who it is for

- **Customers**, who want a quick, clear answer in their own language.
- **Owners and staff of small and mid-sized retailers** with one or more branches, who already run an ERP and want fewer repetitive calls without losing control of prices, bookings and stock.

## How it works

Rahbar is an agent: for each message it decides which tools to use, calls them, and answers only from what they return. Its eight tools read from and write to the ERP:

1. **Understand.** Detect the language (Urdu-only letters such as ٹ and ے separate Urdu from Arabic; common words identify Roman Urdu) and work out the car or phone, the category and preferences.
2. **Find what fits** (`find_fit`): car to tyre sizes, phone to compatible accessories, in all three scripts. The customer is asked to confirm.
3. **Read the ERP** (`search_products`, `compare_products`, `check_stock`, `get_prices`): live catalogue, specs, fixed sale rates set by the owner, and stock per branch calculated from purchase, transfer and sale vouchers.
4. **Write back to the ERP** (`request_transfer`, `handoff_to_staff`): if the customer's branch has none but another does, Rahbar creates a transfer task. Bookings and anything uncertain become staff tasks. Every search is logged as demand, and items asked for but not stocked appear as reorder signals in the owner dashboard.

**Any business:** the agent code is shared. A business is a profile (what it sells, how customers ask, which specs to compare, its price rule, wording in four languages) plus an ERP connector. The demo runs two: Al Majeed Tyres in Lahore (PKR rates) and Noor Mobile, a phone accessories shop in Jeddah (SAR prices). A business can also choose to keep prices with staff.

There are two reasoning engines with the same tools and rules: **Google Gemini with function calling**, and an **offline planner** that needs no API key. If Gemini fails or breaks a rule, Rahbar falls back to the offline engine. Python and FastAPI, a web chat, an owner dashboard, a demo ERP back office where the owner edits rates and records vouchers, and 28 automated tests.

## The data

All data is synthetic, as the challenge rules require. A script builds a demo TijarahOS database for each business: 82 tyres across 7 invented brands and 26 phone accessories across 5 invented brands, each with an invented fixed sale rate and cost, three branches, and stock created by purchase, transfer and sale vouchers. Fitment tables are illustrative. No real customer or business data is used.

## Responsible AI: risks and safeguards

| Risk | Safeguard |
|---|---|
| The model invents a price | Prices come only from the ERP's fixed rates. Any amount in a reply that the ERP didn't return in that turn is blocked and replaced by the rule-based answer. A business can also keep prices with staff, and then price questions become tasks. |
| The model invents a product or stock figure | Facts come only from ERP tools; the offline engine cannot invent by construction. |
| The agent acts on its own | It cannot sell, book or move stock. Transfers and handoffs are tasks that staff approve in the ERP. |
| Wrong fit, for example an unsafe tyre size | Fitment is presented as usual sizes, and the customer always confirms the size or model. |
| Personal data exposure | Phone numbers, ID numbers and number plates are removed before anything is logged. |
| Confident wrong answers | When unsure, Rahbar creates a staff task instead of guessing; off-topic requests are declined. |
| Unequal service across languages | All four languages use the same tools and rules, and tests cover each one. |

## Impact

- **Customers** get an instant answer at any hour, in their own language, without knowing technical sizes.
- **Shops** get fewer repetitive calls, transfers between branches handled as tasks, and a list of what customers want but can't buy, which turns lost sales into reorder decisions.
- **Wider:** small retailers in Pakistan and Saudi Arabia can add AI on top of the ERP they already run, without a custom build. That fits Vision 2030's focus on digitally enabling small businesses.

**Next steps:** a pilot on the live TijarahOS at my family's tyre business, then WhatsApp and Urdu voice (a voice prototype already exists), and more ERP connectors.
