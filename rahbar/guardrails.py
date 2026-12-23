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

# Money amounts the model must never invent in a reply.
MONEY_IN_REPLY = re.compile(
    r"(rs\.?|pkr|sar|riyal|روپے|ريال)\s?\d|\d[\d,]*\s?(rs|pkr|sar|riyals?|روپے|ريال)",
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


def reply_is_safe(reply: str) -> bool:
    """Block any model reply that quotes a price."""
    return not MONEY_IN_REPLY.search(reply)
