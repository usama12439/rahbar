"""Language detection for English, Urdu (script and Roman) and Arabic.

Urdu and Arabic share most letters, so we look for letters that exist in
Urdu but not in standard Arabic. Roman Urdu is detected from common words.
"""
import re

URDU_ONLY = set("ٹڈڑںےہیگپچژک")
ARABIC_BLOCK = re.compile(r"[\u0600-\u06FF]")
ROMAN_URDU_WORDS = {
    "kya", "hai", "hain", "mujhe", "chahiye", "konsa", "kaunsa", "kon", "acha", "achha",
    "behtar", "gari", "gaari", "gaadi", "tyre", "ka", "ki", "ke", "liye", "bata", "batao",
    "dein", "dain", "mein", "main", "hai?", "kitna", "kitne", "kahan", "shukriya", "salam",
    "assalam", "aoa", "bhai", "janab", "nahi", "haan", "koi", "wala", "wali", "aur", "ya",
}


def detect_language(text: str) -> str:
    """Return one of: 'ur' (Urdu script), 'ar' (Arabic), 'ur-roman', 'en'."""
    letters = ARABIC_BLOCK.findall(text)
    if letters:
        if any(ch in URDU_ONLY for ch in text):
            return "ur"
        return "ar"
    words = set(re.findall(r"[a-zA-Z?]+", text.lower()))
    if len(words & ROMAN_URDU_WORDS) >= 2:
        return "ur-roman"
    return "en"
