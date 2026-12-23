"""Reply templates for the offline planner, in English, Urdu, Roman Urdu and Arabic."""
from __future__ import annotations

from .tools import SHOP

T = {
    "greeting": {
        "en": "Welcome to {shop}. I'm Rahbar, the shop's assistant. Tell me your car (for example Corolla or Civic) or the tyre size on your current tyre, and I'll show you what we have.",
        "ur": "{shop_ur} میں خوش آمدید۔ میں رہبر ہوں، دکان کا اسسٹنٹ۔ اپنی گاڑی کا نام (جیسے کرولا یا سوک) یا اپنے موجودہ ٹائر پر لکھا سائز بتائیں، میں آپ کو دستیاب ٹائر دکھاتا ہوں۔",
        "ur-roman": "{shop} mein khush aamdeed. Main Rahbar hoon, shop ka assistant. Apni gaari ka naam (jaise Corolla ya Civic) ya purane tyre par likha size batayein, main aap ko dastiyab tyre dikhata hoon.",
        "ar": "أهلاً بك في {shop_ar}. أنا رهبر، مساعد المحل. أخبرني بنوع سيارتك (مثل كورولا أو سيفيك) أو مقاس الإطار المكتوب على إطارك الحالي، وسأعرض لك المتوفر لدينا.",
    },
    "ask_size": {
        "en": "Which car is it for, or what size is written on the side of your current tyre? It looks like 195/65R15.",
        "ur": "یہ کس گاڑی کے لیے ہے؟ یا اپنے موجودہ ٹائر کی سائیڈ پر لکھا سائز بتائیں، جیسے 195/65R15۔",
        "ur-roman": "Ye kis gaari ke liye hai? Ya purane tyre ki side par likha size batayein, jaise 195/65R15.",
        "ar": "لأي سيارة تحتاج الإطار؟ أو ما المقاس المكتوب على جانب إطارك الحالي؟ يكون بهذا الشكل 195/65R15.",
    },
    "vehicle_sizes": {
        "en": "A {vehicle} usually takes {sizes}. Please check the size printed on your current tyre to be sure.",
        "ur": "{vehicle} میں عام طور پر {sizes} سائز لگتا ہے۔ تسلی کے لیے اپنے موجودہ ٹائر پر لکھا سائز ضرور دیکھ لیں۔",
        "ur-roman": "{vehicle} mein aam tor par {sizes} size lagta hai. Tasalli ke liye purane tyre par likha size zaroor check kar lein.",
        "ar": "سيارة {vehicle} تستخدم عادةً مقاس {sizes}. يُرجى التأكد من المقاس المكتوب على إطارك الحالي.",
    },
    "results_intro": {
        "en": "Here is what we have in {size}:",
        "ur": "{size} سائز میں ہمارے پاس یہ ٹائر موجود ہیں:",
        "ur-roman": "{size} size mein hamare paas ye tyre maujood hain:",
        "ar": "هذا ما لدينا بمقاس {size}:",
    },
    "results_outro": {
        "en": "Want me to compare two of these, or check which branch has them?",
        "ur": "کیا میں ان میں سے دو کا موازنہ کروں، یا بتاؤں کہ کس برانچ میں دستیاب ہیں؟",
        "ur-roman": "Kya main in mein se do ka muqabla karoon, ya bataoon ke kis branch mein dastiyab hain?",
        "ar": "هل تريد أن أقارن بين اثنين منها، أو أتحقق من الفرع المتوفر فيه؟",
    },
    "no_results": {
        "en": "We don't have {size} in the catalogue right now. I've passed your request to the shop team (ticket {ticket}) so they can source it.",
        "ur": "ابھی ہمارے پاس {size} سائز موجود نہیں۔ میں نے آپ کی درخواست شاپ ٹیم کو بھیج دی ہے (ٹکٹ {ticket}) تاکہ وہ منگوا سکیں۔",
        "ur-roman": "Abhi hamare paas {size} size maujood nahi. Main ne aap ki request shop team ko bhej di hai (ticket {ticket}) taake woh mangwa sakein.",
        "ar": "المقاس {size} غير متوفر حالياً. أرسلت طلبك إلى فريق المحل (تذكرة {ticket}) ليتمكنوا من توفيره.",
    },
    "compare_intro": {
        "en": "Side by side:",
        "ur": "دونوں کا موازنہ:",
        "ur-roman": "Dono ka muqabla:",
        "ar": "مقارنة بينهما:",
    },
    "v_life": {"en": "{a} should last longer", "ur": "{a} زیادہ دیر چلے گا", "ur-roman": "{a} zyada dair chalega", "ar": "{a} يدوم أطول"},
    "v_grip": {"en": "{a} grips better on wet roads", "ur": "گیلی سڑک پر {a} کی گرفت بہتر ہے", "ur-roman": "geeli sarak par {a} ki grip behtar hai", "ar": "{a} أفضل تماسكاً على الطريق المبلل"},
    "v_quiet": {"en": "{a} is quieter", "ur": "{a} کم آواز کرتا ہے", "ur-roman": "{a} kam awaaz karta hai", "ar": "{a} أهدأ صوتاً"},
    "v_warranty": {"en": "{a} has the longer warranty", "ur": "{a} کی وارنٹی زیادہ ہے", "ur-roman": "{a} ki warranty zyada hai", "ar": "{a} ضمانه أطول"},
    "v_overall": {"en": "Overall, {a} wins on more of these points.", "ur": "مجموعی طور پر {a} زیادہ پہلوؤں میں بہتر ہے۔", "ur-roman": "Majmooi tor par {a} zyada pehluon mein behtar hai.", "ar": "بشكل عام، يتفوق {a} في نقاط أكثر."},
    "v_even": {"en": "They are evenly matched, so pick on the feature that matters most to you.", "ur": "دونوں تقریباً برابر ہیں، اس لیے وہ خوبی دیکھیں جو آپ کے لیے سب سے اہم ہے۔", "ur-roman": "Dono taqreeban barabar hain, is liye woh khoobi dekhein jo aap ke liye sab se ahem hai.", "ar": "الإطاران متقاربان، فاختر حسب الميزة الأهم بالنسبة لك."},
    "brand_missing": {
        "en": "We don't have {brand} in {size} at the moment. {alt} is the closest match we do have.",
        "ur": "اس وقت {size} سائز میں {brand} موجود نہیں۔ ہمارے پاس اس کے قریب ترین {alt} ہے۔",
        "ur-roman": "Is waqt {size} size mein {brand} maujood nahi. Hamare paas is ke qareeb tareen {alt} hai.",
        "ar": "لا يتوفر {brand} بمقاس {size} حالياً. أقرب بديل لدينا هو {alt}.",
    },
    "stock": {
        "en": "{name}: {lines}. Total {total} in stock.",
        "ur": "{name}: {lines}۔ کل {total} اسٹاک میں ہیں۔",
        "ur-roman": "{name}: {lines}. Total {total} stock mein hain.",
        "ar": "{name}: {lines}. المجموع {total} في المخزون.",
    },
    "price_policy": {
        "en": "Prices change daily with stock and exchange rates, so our team confirms them in person. I've sent your request to the shop (ticket {ticket}); they'll reply with today's price during opening hours.",
        "ur": "قیمتیں اسٹاک اور ڈالر ریٹ کے ساتھ روز بدلتی ہیں، اس لیے ہماری ٹیم خود قیمت بتاتی ہے۔ میں نے آپ کی درخواست دکان کو بھیج دی ہے (ٹکٹ {ticket})، وہ دکان کھلنے کے اوقات میں آج کی قیمت بتا دیں گے۔",
        "ur-roman": "Qeematein stock aur dollar rate ke saath roz badalti hain, is liye hamari team khud qeemat batati hai. Main ne aap ki request shop ko bhej di hai (ticket {ticket}), woh dukaan ke auqaat mein aaj ki qeemat bata denge.",
        "ar": "الأسعار تتغير يومياً حسب المخزون وسعر الصرف، لذلك يؤكدها فريقنا مباشرة. أرسلت طلبك إلى المحل (تذكرة {ticket})، وسيردّون عليك بسعر اليوم خلال ساعات العمل.",
    },
    "booking_policy": {
        "en": "I can't book or hold tyres, but I've passed this to the shop team (ticket {ticket}). Visit any branch and they'll fit them for you.",
        "ur": "میں بکنگ نہیں کر سکتا، لیکن میں نے یہ شاپ ٹیم کو بھیج دیا ہے (ٹکٹ {ticket})۔ کسی بھی برانچ میں تشریف لائیں، وہ ٹائر لگا دیں گے۔",
        "ur-roman": "Main booking nahi kar sakta, lekin main ne ye shop team ko bhej diya hai (ticket {ticket}). Kisi bhi branch mein tashreef layein, woh tyre laga denge.",
        "ar": "لا يمكنني الحجز، لكنني أرسلت طلبك إلى فريق المحل (تذكرة {ticket}). تفضّل بزيارة أي فرع وسيقومون بتركيب الإطارات لك.",
    },
    "shop_info": {
        "en": "{shop} is open {hours}. Branches: {branches}.",
        "ur": "{shop_ur} {hours_ur} کھلی رہتی ہے۔ برانچیں: {branches}۔",
        "ur-roman": "{shop} {hours} khuli rehti hai. Branches: {branches}.",
        "ar": "{shop_ar} مفتوح {hours_ar}. الفروع: {branches}.",
    },
    "out_of_scope": {
        "en": "I can only help with tyres at {shop}: sizes, comparisons and stock. For anything else, please contact the shop directly.",
        "ur": "میں صرف {shop_ur} کے ٹائروں کے بارے میں مدد کر سکتا ہوں: سائز، موازنہ اور اسٹاک۔ باقی معلومات کے لیے براہ راست دکان سے رابطہ کریں۔",
        "ur-roman": "Main sirf {shop} ke tyres ke baare mein madad kar sakta hoon: size, muqabla aur stock. Baqi maloomat ke liye seedha dukaan se rabta karein.",
        "ar": "يمكنني المساعدة فقط في إطارات {shop_ar}: المقاسات والمقارنة والمخزون. لأي شيء آخر، يُرجى التواصل مع المحل مباشرة.",
    },
    "unsure": {
        "en": "I'm not sure about that one, so I've passed it to the shop team (ticket {ticket}) rather than guess.",
        "ur": "اس بارے میں مجھے یقین نہیں، اس لیے اندازہ لگانے کے بجائے میں نے یہ شاپ ٹیم کو بھیج دیا ہے (ٹکٹ {ticket})۔",
        "ur-roman": "Is baare mein mujhe yaqeen nahi, is liye andaza lagane ke bajaye main ne ye shop team ko bhej diya hai (ticket {ticket}).",
        "ar": "لست متأكداً من ذلك، لذا أرسلته إلى فريق المحل (تذكرة {ticket}) بدلاً من التخمين.",
    },
}

LABELS = {
    "tier": {
        "en": {"premium": "premium", "mid": "mid-range", "value": "value"},
        "ur": {"premium": "پریمیم", "mid": "درمیانہ", "value": "کفایتی"},
        "ur-roman": {"premium": "premium", "mid": "darmiyana", "value": "kifayati"},
        "ar": {"premium": "فاخر", "mid": "متوسط", "value": "اقتصادي"},
    },
    "line": {
        "en": "{name} ({tier}, made in {origin}): tread life {treadwear}, wet grip {wet_grip}, {noise_db} dB, {warranty} km warranty, {stock}",
        "ur": "{name} ({tier}، {origin}): ٹریڈ لائف {treadwear}، گیلی سڑک پر گرفت {wet_grip}، آواز {noise_db} ڈیسیبل، {warranty} کلومیٹر وارنٹی، {stock}",
        "ur-roman": "{name} ({tier}, {origin}): tread life {treadwear}, wet grip {wet_grip}, {noise_db} dB, {warranty} km warranty, {stock}",
        "ar": "{name} ({tier}، {origin}): عمر المداس {treadwear}، التماسك على المبلل {wet_grip}، {noise_db} ديسيبل، ضمان {warranty} كم، {stock}",
    },
    "in_stock": {"en": "in stock", "ur": "اسٹاک میں", "ur-roman": "stock mein", "ar": "متوفر"},
    "out_stock": {"en": "out of stock", "ur": "اسٹاک ختم", "ur-roman": "stock khatam", "ar": "غير متوفر"},
    "or": {"en": " or ", "ur": " یا ", "ur-roman": " ya ", "ar": " أو "},
    "and": {"en": " and ", "ur": " اور ", "ur-roman": " aur ", "ar": " و"},
    "sep": {"en": ", ", "ur": "، ", "ur-roman": ", ", "ar": "، "},
    "origin": {
        "ur": {"Japan": "جاپان", "Germany": "جرمنی", "South Korea": "جنوبی کوریا", "Thailand": "تھائی لینڈ", "China": "چین"},
        "ar": {"Japan": "اليابان", "Germany": "ألمانيا", "South Korea": "كوريا الجنوبية", "Thailand": "تايلاند", "China": "الصين"},
    },
    "row": {
        "en": ["Tread life", "Wet grip", "Noise", "Warranty", "In stock"],
        "ur": ["ٹریڈ لائف", "گیلی سڑک پر گرفت", "آواز", "وارنٹی", "اسٹاک"],
        "ur-roman": ["Tread life", "Wet grip", "Awaaz", "Warranty", "Stock"],
        "ar": ["عمر المداس", "التماسك على المبلل", "الضجيج", "الضمان", "المخزون"],
    },
}


def ltr(text, lang: str) -> str:
    """Isolate Latin text (sizes, brand names) inside right-to-left Urdu and Arabic."""
    t = str(text)
    if lang in ("ur", "ar") and any(c.isascii() and c.isalnum() for c in t) \
            and not any("\u0600" <= c <= "\u06ff" or c == "\u2066" for c in t):
        return f"\u2066{text}\u2069"
    return str(text)


def say(key: str, lang: str, **kw) -> str:
    kw = {k: ltr(v, lang) for k, v in kw.items()}
    base = {"shop": SHOP["name"], "shop_ur": SHOP["name_ur"], "shop_ar": SHOP["name_ar"],
            "hours": SHOP["hours"], "hours_ur": SHOP["hours_ur"], "hours_ar": SHOP["hours_ar"]}
    return T[key][lang].format(**(base | kw))


def tyre_line(t: dict, lang: str) -> str:
    origin = LABELS["origin"].get(lang, {}).get(t["origin"], t["origin"])
    stock = LABELS["in_stock" if t["in_stock_total"] else "out_stock"][lang]
    return LABELS["line"][lang].format(
        name=ltr(f'{t["brand"]} {t["model"]}', lang), tier=LABELS["tier"][lang][t["tier"]], origin=origin,
        treadwear=ltr(t["treadwear"], lang), wet_grip=ltr(t["wet_grip"], lang), noise_db=ltr(t["noise_db"], lang),
        warranty=ltr(f'{t["warranty_km"]:,}', lang), stock=stock)


def branch_name(key_or_name: str, lang: str) -> str:
    for b in SHOP["branches"].values():
        if key_or_name in (b["name"],):
            return {"ur": b["name_ur"], "ar": b["name_ar"]}.get(lang, b["name"])
    return key_or_name
