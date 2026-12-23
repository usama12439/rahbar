# Rahbar: design brief

**An AI sales assistant for tyre shops, in English, Urdu, Roman Urdu and Arabic**  
Usama Majeed · Beyond Data Challenge, NextGen2030 2.0

## The problem

Tyre shops in Pakistan and the Gulf answer the same questions all day: which size fits my car, which brand is better, do you have it, are you open. My family's tyre business in Lahore has a head office and branches, and staff answer these calls and messages one at a time while serving customers at the counter. Three things make it harder than it sounds:

- **Customers often don't know their tyre size.** They know their car, not "195/65R15".
- **They write in different languages and scripts.** English, Urdu script, Roman Urdu, and in the Gulf, Arabic, often mixed in one conversation.
- **Small shops can't staff a phone line all day.** Questions that arrive when staff are busy or the shop is closed go unanswered, and the customer buys elsewhere.

## Who it is for

- **Customers** who want a quick, clear answer in their own language.
- **Shop owners and staff** at small and mid-sized tyre and auto-parts retailers with one or more branches, who want fewer repetitive calls without losing control of prices and bookings.

## How it works

Rahbar is an agent: for each message it decides which tools to use, calls them, and writes the answer only from what they return.

1. **Understand.** Detect the language (Urdu letters such as ٹ and ے separate Urdu from Arabic; common words identify Roman Urdu) and work out the car, size and preferences (budget, origin, highway or desert use).
2. **Check fitment.** `find_vehicle_size` returns the usual sizes for the car, recognising names in all three scripts (Corolla, کرولا, كورولا). The agent always asks the customer to confirm the size on their tyre.
3. **Search and compare.** `search_tyres` filters the shop's catalogue; `compare_tyres` compares tread life, wet grip, noise and warranty; `check_stock` shows stock per branch.
4. **Hand over.** `handoff_to_staff` creates a ticket for prices, bookings and anything the agent is unsure about. The owner dashboard shows every ticket and conversation.

There are two reasoning engines with the same tools and rules: **Google Gemini with function calling**, and an **offline deterministic planner** that needs no API key. If Gemini fails or breaks a rule, Rahbar falls back to the offline engine. The app is a Python FastAPI service with a web chat and owner dashboard, and has 20 automated tests.

## The data

All data is synthetic, as the challenge rules require. A script generates 81 tyres across 7 invented brands (premium, mid-range and value; origins including Japan, Korea and China), with tread life, wet grip, noise, warranty and stock for three branches. The fitment table lists common sizes for 14 popular cars and is illustrative. The catalogue contains **no prices**, by design. No real customer or business data is used.

## Responsible AI: risks and safeguards

| Risk | Safeguard |
|---|---|
| The model invents a price or discount | Price questions go to staff before the model is called; any model reply containing an amount is blocked and replaced by the rule-based answer. |
| The model invents a tyre or stock figure | Facts come only from tool results; the system prompt forbids anything else, and the offline engine cannot invent by construction. |
| Wrong tyre fitted for safety | Fitment sizes are presented as usual sizes, and the customer is always asked to confirm the size on their current tyre. |
| Personal data exposure | Phone numbers, ID numbers and number plates are removed before anything is logged; the agent never asks for them. |
| Confident wrong answers | When unsure, the agent creates a ticket for staff rather than guessing. Off-topic requests are declined. |
| Unequal service across languages | All four languages use the same tools and rules, and the tests check each one. |
| Over-reliance on automation | Prices, bookings and complaints stay with people; the owner sees every conversation and handoff. |

## Impact

- **For customers:** an instant answer at any hour, in their own language, without needing to know their tyre size.
- **For shops:** fewer repetitive calls, no missed questions after hours, and a dashboard showing what customers ask for, including sizes the shop doesn't stock.
- **Wider:** small retailers are a large part of the economy in Pakistan and Saudi Arabia, and most can't afford custom AI. Rahbar runs on modest hardware, works without an API key, and its catalogue format fits any parts retailer, which matches Vision 2030's focus on digitally enabling small businesses.

**Next steps:** pilot at my family's shop with real stock (prices still with staff), add WhatsApp and voice (an Urdu voice version already exists as a prototype), and add Arabic fitment for Gulf car models.
