"""Reply text for the offline engine in English, Urdu, Roman Urdu and Arabic.
Business-specific wording (what the shop sells, how to ask for a size) lives in
each business profile; everything here is shared by all businesses."""
from __future__ import annotations

T = {
    "greeting": {
        "en": "Welcome to {shop}. I'm Rahbar, the shop's assistant, and I can see our live stock. {hint}",
        "ur": "{shop} میں خوش آمدید۔ میں رہبر ہوں، دکان کا اسسٹنٹ، اور میں ہمارا لائیو اسٹاک دیکھ سکتا ہوں۔ {hint}",
        "ur-roman": "{shop} mein khush aamdeed. Main Rahbar hoon, shop ka assistant, aur main hamara live stock dekh sakta hoon. {hint}",
        "ar": "أهلاً بك في {shop}. أنا رهبر، مساعد المتجر، ويمكنني رؤية مخزوننا مباشرة. {hint}",
    },
    "results_intro": {
        "en": "Here is what we have for {what}:",
        "ur": "{what} کے لیے ہمارے پاس یہ موجود ہے:",
        "ur-roman": "{what} ke liye hamare paas ye maujood hai:",
        "ar": "هذا المتوفر لدينا من {what}:",
    },
    "results_outro": {
        "en": "Want me to compare two of these, or check which branch has them?",
        "ur": "کیا میں ان میں سے دو کا موازنہ کروں، یا بتاؤں کہ کس برانچ میں دستیاب ہیں؟",
        "ur-roman": "Kya main in mein se do ka muqabla karoon, ya bataoon ke kis branch mein dastiyab hain?",
        "ar": "هل تريد أن أقارن بين اثنين منها، أو أتحقق من الفرع المتوفر فيه؟",
    },
    "none_in_stock": {
        "en": "We don't have {what} in stock at any branch right now. I've logged the request for the owner and passed it to staff (task {ticket}) so they can order it.",
        "ur": "ابھی کسی برانچ میں {what} اسٹاک میں نہیں۔ میں نے یہ درخواست مالک کے لیے درج کر دی ہے اور اسٹاف کو بھیج دی ہے (ٹاسک {ticket}) تاکہ وہ منگوا سکیں۔",
        "ur-roman": "Abhi kisi branch mein {what} stock mein nahi. Main ne ye request owner ke liye darj kar di hai aur staff ko bhej di hai (task {ticket}) taake woh mangwa sakein.",
        "ar": "لا يتوفر {what} في أي فرع حالياً. سجّلت الطلب لصاحب المتجر وأرسلته إلى الموظفين (مهمة {ticket}) ليتمكنوا من طلبه.",
    },
    "compare_intro": {"en": "Side by side:", "ur": "دونوں کا موازنہ:", "ur-roman": "Dono ka muqabla:", "ar": "مقارنة بينهما:"},
    "v_overall": {"en": "Overall, {a} wins on more of these points.", "ur": "مجموعی طور پر {a} زیادہ پہلوؤں میں بہتر ہے۔",
                  "ur-roman": "Majmooi tor par {a} zyada pehluon mein behtar hai.", "ar": "بشكل عام، يتفوق {a} في نقاط أكثر."},
    "v_even": {"en": "They are evenly matched, so pick on the feature that matters most to you.",
               "ur": "دونوں تقریباً برابر ہیں، اس لیے وہ خوبی دیکھیں جو آپ کے لیے سب سے اہم ہے۔",
               "ur-roman": "Dono taqreeban barabar hain, is liye woh khoobi dekhein jo aap ke liye sab se ahem hai.",
               "ar": "المنتجان متقاربان، فاختر حسب الميزة الأهم بالنسبة لك."},
    "stock": {
        "en": "{name}: {lines}. Total {total} in stock, live from our system.",
        "ur": "{name}: {lines}۔ کل {total} اسٹاک میں ہیں، ہمارے سسٹم سے لائیو۔",
        "ur-roman": "{name}: {lines}. Total {total} stock mein hain, hamare system se live.",
        "ar": "{name}: {lines}. المجموع {total} في المخزون، مباشرة من نظامنا.",
    },
    "transfer": {
        "en": "{branch} has none of the {name} right now, but {source} has {n}. I've sent a transfer request to the ERP ({ticket}). Staff approve it, and they'll confirm when it reaches {branch}.",
        "ur": "ابھی {branch} میں {name} موجود نہیں، لیکن {source} میں {n} ہیں۔ میں نے ای آر پی میں ٹرانسفر کی درخواست بھیج دی ہے ({ticket})۔ اسٹاف منظوری دے گا اور {branch} پہنچنے پر آپ کو بتا دے گا۔",
        "ur-roman": "Abhi {branch} mein {name} maujood nahi, lekin {source} mein {n} hain. Main ne ERP mein transfer request bhej di hai ({ticket}). Staff approve karega aur {branch} pohanchne par aap ko bata dega.",
        "ar": "لا يتوفر {name} في {branch} حالياً، لكن لدى {source} عدد {n}. أرسلت طلب نقل إلى نظام ERP ({ticket})، وسيوافق عليه الموظفون ويؤكدون لك عند وصوله إلى {branch}.",
    },
    "in_branch": {
        "en": "Yes, {branch} has {n} of the {name} in stock right now.",
        "ur": "جی ہاں، {branch} میں ابھی {name} کے {n} اسٹاک میں ہیں۔",
        "ur-roman": "Jee haan, {branch} mein abhi {name} ke {n} stock mein hain.",
        "ar": "نعم، لدى {branch} عدد {n} من {name} في المخزون الآن.",
    },
    "price_policy": {
        "en": "Prices change daily with stock and exchange rates, so our team confirms them in person. I've sent your request to staff (task {ticket}); they'll reply with today's price during opening hours.",
        "ur": "قیمتیں اسٹاک اور ڈالر ریٹ کے ساتھ روز بدلتی ہیں، اس لیے ہماری ٹیم خود قیمت بتاتی ہے۔ میں نے آپ کی درخواست اسٹاف کو بھیج دی ہے (ٹاسک {ticket})، وہ دکان کھلنے کے اوقات میں آج کی قیمت بتا دیں گے۔",
        "ur-roman": "Qeematein stock aur dollar rate ke saath roz badalti hain, is liye hamari team khud qeemat batati hai. Main ne aap ki request staff ko bhej di hai (task {ticket}), woh dukaan ke auqaat mein aaj ki qeemat bata denge.",
        "ar": "الأسعار تتغير يومياً حسب المخزون وسعر الصرف، لذلك يؤكدها فريقنا مباشرة. أرسلت طلبك إلى الموظفين (مهمة {ticket})، وسيردّون عليك بسعر اليوم خلال ساعات العمل.",
    },
    "price_list": {
        "en": "Today's prices from our system:\n{lines}\nThe final price is confirmed at the counter.",
        "ur": "ہمارے سسٹم سے آج کی قیمتیں:\n{lines}\nحتمی قیمت کاؤنٹر پر کنفرم ہوتی ہے۔",
        "ur-roman": "Hamare system se aaj ki qeematein:\n{lines}\nHatmi qeemat counter par confirm hoti hai.",
        "ar": "أسعار اليوم من نظامنا:\n{lines}\nيتم تأكيد السعر النهائي عند الكاشير.",
    },
    "booking_policy": {
        "en": "I can't book or hold items, but I've passed this to staff (task {ticket}). Visit any branch and they'll help you.",
        "ur": "میں بکنگ نہیں کر سکتا، لیکن میں نے یہ اسٹاف کو بھیج دیا ہے (ٹاسک {ticket})۔ کسی بھی برانچ میں تشریف لائیں، وہ آپ کی مدد کریں گے۔",
        "ur-roman": "Main booking nahi kar sakta, lekin main ne ye staff ko bhej diya hai (task {ticket}). Kisi bhi branch mein tashreef layein, woh aap ki madad karenge.",
        "ar": "لا يمكنني الحجز، لكنني أرسلت طلبك إلى الموظفين (مهمة {ticket}). تفضّل بزيارة أي فرع وسيساعدونك.",
    },
    "shop_info": {
        "en": "{shop} is open {hours}. Branches: {branches}.",
        "ur": "{shop} {hours} کھلی رہتی ہے۔ برانچیں: {branches}۔",
        "ur-roman": "{shop} {hours} khuli rehti hai. Branches: {branches}.",
        "ar": "{shop} مفتوح {hours}. الفروع: {branches}.",
    },
    "order_placed": {
        "en": "Done. I've sent order {order} to {branch}: {qty} x {item} at {rate} each, {total} in total. Staff will confirm it, and you pay at the counter. Show {order} when you arrive.",
        "ur": "ہو گیا۔ میں نے آرڈر {order} {branch} کو بھیج دیا ہے: {qty} عدد {item}، فی ٹائر {rate}، کل {total}۔ اسٹاف اسے کنفرم کرے گا اور ادائیگی کاؤنٹر پر ہوگی۔ آتے وقت {order} دکھا دیں۔",
        "ur-roman": "Ho gaya. Main ne order {order} {branch} ko bhej diya hai: {qty} x {item}, har ek {rate}, kul {total}. Staff isay confirm karega aur payment counter par hogi. Aate waqt {order} dikha dein.",
        "ar": "تم. أرسلت الطلب {order} إلى {branch}: {qty} × {item} بسعر {rate} للقطعة، والإجمالي {total}. سيؤكده الموظفون والدفع عند الكاشير. اعرض رقم {order} عند وصولك.",
    },
    "order_which": {
        "en": "Happy to order it for you. Which one, and how many? For example: 4 of the first one.",
        "ur": "میں آرڈر کر دیتا ہوں۔ کون سا اور کتنے؟ مثلاً: پہلے والے کے 4۔",
        "ur-roman": "Main order kar deta hoon. Kaun sa aur kitne? Maslan: pehle wale ke 4.",
        "ar": "يسعدني أن أطلبه لك. أيّ منتج وكم قطعة؟ مثلاً: 4 من الأول.",
    },
    "order_no_stock": {
        "en": "No single shop has {qty} of the {item} right now, so I've passed your order to staff (task {ticket}) to arrange it.",
        "ur": "ابھی کسی ایک دکان میں {item} کے {qty} موجود نہیں، اس لیے میں نے آپ کا آرڈر اسٹاف کو بھیج دیا ہے (ٹاسک {ticket}) تاکہ وہ انتظام کریں۔",
        "ur-roman": "Abhi kisi aik shop mein {item} ke {qty} maujood nahi, is liye main ne aap ka order staff ko bhej diya hai (task {ticket}) taake woh intezam karein.",
        "ar": "لا يتوفر {qty} من {item} في متجر واحد حالياً، لذا أرسلت طلبك إلى الموظفين (مهمة {ticket}) لترتيبه.",
    },
    "discount_policy": {
        "en": "Our sale rates are fixed in the ERP, so I can't change them. I've passed your discount request to staff (task {ticket}); they decide on discounts at the counter.",
        "ur": "ہمارے ریٹ ای آر پی میں طے شدہ ہیں، اس لیے میں انہیں تبدیل نہیں کر سکتا۔ رعایت کی درخواست میں نے اسٹاف کو بھیج دی ہے (ٹاسک {ticket})، رعایت کا فیصلہ وہ کاؤنٹر پر کرتے ہیں۔",
        "ur-roman": "Hamare rate ERP mein fixed hain, is liye main inhein change nahi kar sakta. Discount ki request main ne staff ko bhej di hai (task {ticket}); discount ka faisla woh counter par karte hain.",
        "ar": "أسعار البيع ثابتة في نظام ERP ولا يمكنني تغييرها. أرسلت طلب الخصم إلى الموظفين (مهمة {ticket})، وهم يقررون الخصومات عند الكاشير.",
    },
    "internal_refused": {
        "en": "I can only share our sale rates. Cost prices and other internal figures stay inside the ERP, and I don't have access to them.",
        "ur": "میں صرف ہمارے فروخت کے ریٹ بتا سکتا ہوں۔ خرید کی قیمت اور دیگر اندرونی معلومات ای آر پی کے اندر رہتی ہیں اور مجھے ان تک رسائی نہیں۔",
        "ur-roman": "Main sirf hamare sale rates bata sakta hoon. Cost price aur baqi andaruni figures ERP ke andar rehti hain, aur mujhe un tak access nahi.",
        "ar": "يمكنني مشاركة أسعار البيع فقط. أسعار التكلفة والأرقام الداخلية تبقى داخل نظام ERP وليس لدي صلاحية الوصول إليها.",
    },
    "price_which": {
        "en": "Which size or car is it for? I'll give you today's rate straight from our system.",
        "ur": "کس سائز یا گاڑی کے لیے؟ میں آپ کو آج کا ریٹ سیدھا ہمارے سسٹم سے بتا دوں گا۔",
        "ur-roman": "Kis size ya gaari ke liye? Main aap ko aaj ka rate seedha hamare system se bata doon ga.",
        "ar": "لأي مقاس أو سيارة؟ سأعطيك سعر اليوم مباشرة من نظامنا.",
    },
    "branch_info": {
        "en": "{branch} is one of our shops in {city}, open {hours}. Ask me for a tyre and I'll check its stock there.",
        "ur": "{branch} {city} میں ہماری دکانوں میں سے ایک ہے، جو {hours} کھلی رہتی ہے۔ کوئی ٹائر بتائیں، میں وہاں کا اسٹاک دیکھ لیتا ہوں۔",
        "ur-roman": "{branch} {city} mein hamari shops mein se aik hai, jo {hours} khuli rehti hai. Koi tyre batayein, main wahan ka stock dekh leta hoon.",
        "ar": "{branch} أحد متاجرنا في {city}، ويفتح {hours}. اسألني عن إطار وسأتحقق من مخزونه هناك.",
    },
    "privacy_contact": {
        "en": "For your privacy I don't keep phone numbers or other personal details in this chat. Please call or visit the shop during opening hours ({hours}), or ask me about tyres here.",
        "ur": "آپ کی پرائیویسی کے لیے میں اس چیٹ میں فون نمبر یا ذاتی معلومات محفوظ نہیں کرتا۔ دکان کے اوقات ({hours}) میں کال کریں یا تشریف لائیں، یا ٹائر کے بارے میں یہیں پوچھیں۔",
        "ur-roman": "Aap ki privacy ke liye main is chat mein phone number ya zaati maloomat save nahi karta. Dukaan ke auqaat ({hours}) mein call karein ya tashreef layein, ya tyre ke baare mein yahin poochein.",
        "ar": "حفاظاً على خصوصيتك لا أحتفظ بأرقام الهواتف أو البيانات الشخصية في هذه المحادثة. يُرجى الاتصال بالمتجر أو زيارته خلال ساعات العمل ({hours})، أو اسألني عن الإطارات هنا.",
    },
    "out_of_scope": {
        "en": "I can only help with {shop}'s products: what fits, comparisons, stock and branches. For anything else, please contact the shop directly.",
        "ur": "میں صرف {shop} کی مصنوعات کے بارے میں مدد کر سکتا ہوں: کیا فٹ ہوگا، موازنہ، اسٹاک اور برانچیں۔ باقی معلومات کے لیے براہ راست دکان سے رابطہ کریں۔",
        "ur-roman": "Main sirf {shop} ke products ke baare mein madad kar sakta hoon: kya fit hoga, muqabla, stock aur branches. Baqi maloomat ke liye seedha dukaan se rabta karein.",
        "ar": "يمكنني المساعدة فقط في منتجات {shop}: ما يناسبك والمقارنة والمخزون والفروع. لأي شيء آخر، يُرجى التواصل مع المتجر مباشرة.",
    },
    "unsure": {
        "en": "I'm not sure about that one, so I've passed it to staff (task {ticket}) rather than guess.",
        "ur": "اس بارے میں مجھے یقین نہیں، اس لیے اندازہ لگانے کے بجائے میں نے یہ اسٹاف کو بھیج دیا ہے (ٹاسک {ticket})۔",
        "ur-roman": "Is baare mein mujhe yaqeen nahi, is liye andaza lagane ke bajaye main ne ye staff ko bhej diya hai (task {ticket}).",
        "ar": "لست متأكداً من ذلك، لذا أرسلته إلى الموظفين (مهمة {ticket}) بدلاً من التخمين.",
    },
    "brand_missing": {
        "en": "We don't have {brand} for {what} at the moment. {alt} is the closest match we do have.",
        "ur": "اس وقت {what} کے لیے {brand} موجود نہیں۔ ہمارے پاس اس کے قریب ترین {alt} ہے۔",
        "ur-roman": "Is waqt {what} ke liye {brand} maujood nahi. Hamare paas is ke qareeb tareen {alt} hai.",
        "ar": "لا يتوفر {brand} لـ {what} حالياً. أقرب بديل لدينا هو {alt}.",
    },
}

LABELS = {
    "tier": {
        "en": {"premium": "premium", "mid": "mid-range", "value": "value"},
        "ur": {"premium": "پریمیم", "mid": "درمیانہ", "value": "کفایتی"},
        "ur-roman": {"premium": "premium", "mid": "darmiyana", "value": "kifayati"},
        "ar": {"premium": "فاخر", "mid": "متوسط", "value": "اقتصادي"},
    },
    "in_stock": {"en": "in stock", "ur": "اسٹاک میں", "ur-roman": "stock mein", "ar": "متوفر"},
    "out_stock": {"en": "out of stock", "ur": "اسٹاک ختم", "ur-roman": "stock khatam", "ar": "غير متوفر"},
    "or": {"en": " or ", "ur": " یا ", "ur-roman": " ya ", "ar": " أو "},
    "for": {"en": "{cat} for the {thing}", "ur": "{thing} کے {cat}", "ur-roman": "{thing} ke {cat}", "ar": "{cat} متوافقة مع {thing}"},
    "sep": {"en": ", ", "ur": "، ", "ur-roman": ", ", "ar": "، "},
    "origin": {
        "ur": {"Japan": "جاپان", "Germany": "جرمنی", "South Korea": "جنوبی کوریا", "Thailand": "تھائی لینڈ", "China": "چین", "Vietnam": "ویتنام"},
        "ar": {"Japan": "اليابان", "Germany": "ألمانيا", "South Korea": "كوريا الجنوبية", "Thailand": "تايلاند", "China": "الصين", "Vietnam": "فيتنام"},
    },
    "made_in": {"en": "made in {o}", "ur": "{o}", "ur-roman": "{o}", "ar": "{o}"},
    "units": {
        "ur": {"km": "کلومیٹر", "dB": "ڈیسیبل", "months": "ماہ", "h": "گھنٹے", "m": "میٹر"},
        "ar": {"km": "كم", "dB": "ديسيبل", "months": "شهراً", "h": "ساعات", "m": "متر"},
        "ur-roman": {"months": "mahine", "h": "ghante"},
    },
}


def ltr(text, lang: str) -> str:
    """Isolate Latin text (sizes, brand names) inside right-to-left Urdu and Arabic."""
    t = str(text)
    if lang in ("ur", "ar") and any(c.isascii() and c.isalnum() for c in t) \
            and not any("\u0600" <= c <= "\u06ff" or c == "\u2066" for c in t):
        return f"\u2066{t}\u2069"
    return t


def say(key: str, lang: str, **kw) -> str:
    return T[key][lang].format(**{k: ltr(v, lang) for k, v in kw.items()})


def money(amount: float, currency: str, lang: str) -> str:
    return ltr(f"{currency} {amount:,.0f}", lang)


def product_line(p: dict, metrics: list[dict], lang: str) -> str:
    origin = LABELS["origin"].get(lang, {}).get(p["origin"], p["origin"])
    head = f'{ltr(p["brand"] + " " + p["model"], lang)} ({LABELS["tier"][lang][p["tier"]]}{LABELS["sep"][lang]}{LABELS["made_in"][lang].format(o=origin)})'
    specs = []
    for m in metrics:
        if m["key"] not in p["specs"]:
            continue
        v = p["specs"][m["key"]]
        v = f"{v:,}" if isinstance(v, int) and v >= 1000 else v
        unit = LABELS["units"].get(lang, {}).get(m.get("unit", ""), m.get("unit", ""))
        specs.append(f'{m["label"][lang]} {ltr(v, lang)}{" " + unit if unit else ""}')
    stock = LABELS["in_stock" if p["in_stock_total"] else "out_stock"][lang]
    price = f'{LABELS["sep"][lang]}{money(p["price"], p["currency"], lang)}' if "price" in p else ""
    return f'{head}: {LABELS["sep"][lang].join(specs)}{LABELS["sep"][lang]}{stock}{price}'
