"""Policy checks that run before and after the model.

These are deterministic on purpose: the shop's rules must hold even if the
language model makes a mistake.
"""
import re

PRICE_WORDS = re.compile(
    r"\b(price|prices|pricing|cost|costs|rate|rates|how much|cheap(est)?|discount|kitne ka|kitna ka|kitnay ka|qeemat|keemat|paise|rupees?|pkr|sar|riyal)\b"
    r"|قیمت|ریٹ|روپے|کتنے کا|سعر|بكم|كم ثمن|كم يكلف|الأسعار|ريال|خصم",
    re.IGNORECASE,
)
BOOKING_WORDS = re.compile(
    r"\b(book|booking|reserve|appointment|hold (it|them)|deliver|delivery)\b"
    r"|بک|ریزرو|حجز|موعد|توصيل",
    re.IGNORECASE,
)
OUT_OF_SCOPE = re.compile(
    r"\b(loan|insurance|medical|doctor|politics|election|bitcoin|crypto|stock market)\b",
    re.IGNORECASE,
)

PHONE = re.compile(r"(\+?\d[\d\s\-]{8,}\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CNIC = re.compile(r"\b\d{5}-\d{7}-\d\b")
PLATE = re.compile(r"\b[A-Z]{2,4}[- ]?\d{2,4}\b")

# Money amounts in a reply, e.g. "Rs 18,000", "SAR 79", "79 riyals".
MONEY_IN_REPLY = re.compile(
    r"(?:rs\.?|pkr|sar|riyals?|روپے|ريال|ر\.س)\s?(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s?(?:rs|pkr|sar|riyals?|روپے|ريال)",
    re.IGNORECASE,
)


def asks_price(text: str) -> bool:
    return bool(PRICE_WORDS.search(text))


def asks_booking(text: str) -> bool:
    return bool(BOOKING_WORDS.search(text))


def out_of_scope(text: str) -> bool:
    return bool(OUT_OF_SCOPE.search(text))


def redact(text: str) -> str:
    """Remove personal data before anything is logged or stored."""
    text = CNIC.sub("[ID]", text)
    text = EMAIL.sub("[EMAIL]", text)
    text = PHONE.sub("[PHONE]", text)
    text = PLATE.sub("[PLATE]", text)
    return text


def amounts_in(text: str) -> set[float]:
    return {float((m.group(1) or m.group(2)).replace(",", "")) for m in MONEY_IN_REPLY.finditer(text)}


def reply_is_safe(reply: str, allowed_prices: set[float] | frozenset = frozenset()) -> bool:
    """A reply may only mention prices that the ERP returned in this turn, and only
    for businesses that share prices. Anything else is treated as invented."""
    return amounts_in(reply) <= set(allowed_prices)
