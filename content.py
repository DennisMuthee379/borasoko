"""Everything the help desk SAYS lives in this file.

Shop staff can edit this file without touching any other code.

Each topic has:
  title    - the button text
  strong   - words or phrases that clearly mean this topic
  weak     - words that only hint at it (e.g. "open" could mean hours OR account)
  answer   - the reply
  related  - ids of topics offered as follow-up buttons
  menu     - True shows it in the main topic bar
  action   - "track_order" or "handoff" shows a small form under the answer
  smalltalk - greetings/thanks; only used if nothing else matches
"""

# ---------------------------------------------------------------------------
# TODO: replace every value below with your real details.
# The server prints a warning at start-up while any placeholder remains.
# ---------------------------------------------------------------------------
STORE = {
    "phone": "0705856703",
    "whatsapp": "0705856703",
    "email": "deniswanyoike2020@gmail.com",
    "pochi": "0705856703",
    "hours": "Monday to Saturday, 8 am to 6 pm",
    "hours_sw": "Jumatatu hadi Jumamosi, saa 2 asubuhi hadi saa 12 jioni",
}
DELIVERY_FEE = 0   # KES added to every online order. Set your real delivery fee.

# Answers marked CHECK describe how a typical supermarket works.
# Confirm or rewrite them to match Soko Bora.

TOPICS = [
    {
        "id": "delivery", "title": "Delivery", "menu": True,
        "strong": ["delivery", "deliver", "shipping", "courier", "rider",
                   "peleka", "usafirishaji", "how long", "when will it arrive"],
        "weak": ["arrive", "ship"],
        "answer": "Standard delivery takes 3-5 days.\n"
                  "You'll get an SMS when your order leaves the store and when the rider is close.",
        "related": ["delivery_areas", "track_order", "how_to_order"],
    },
    {   # CHECK
        "id": "delivery_areas", "title": "Delivery areas & fees",
        "strong": ["delivery fee", "delivery cost", "delivery charge", "free delivery",
                   "do you deliver to", "delivery area", "areas"],
        "weak": ["fee", "fees", "charges", "location"],
        "answer": "We deliver within Nairobi and nearby towns.\n"
                  "The delivery fee is shown at checkout before you pay.",
        "related": ["delivery", "bulk_orders"],
    },
    {
        "id": "track_order", "title": "Track my order", "menu": True, "action": "track_order",
        "strong": ["track", "tracking", "where is my order", "order status", "late",
                   "delayed", "not arrived", "not delivered", "haijafika"],
        "weak": ["status", "order number"],
        "answer": "Enter your order number and the last 4 digits of the phone number "
                  "you ordered with, and I'll check it for you.",
        "related": ["delivery", "contact"],
    },
    {
        "id": "payment", "title": "Payment", "menu": True,
        "strong": ["payment", "pay", "paying", "visa", "mastercard", "malipo", "lipa",
                   "payment methods", "credit card", "debit card"],
        "weak": ["card", "cash", "methods"],
        "answer": "We accept M-Pesa (Pochi la Biashara), Visa, and Mastercard.",
        "related": ["mpesa", "refunds", "vouchers"],
    },
    {
        "id": "mpesa", "title": "Paying with M-Pesa",
        "strong": ["mpesa", "m pesa", "pochi", "pochi la biashara", "till number", "stk", "lipa na mpesa",
                   "payment failed", "paid twice", "double payment"],
        "weak": ["till"],
        "answer": f"Pay with M-Pesa Pochi la Biashara: send the money to {STORE['pochi']}.\n"
                  f"After paying, send your order number and the M-Pesa confirmation code on WhatsApp ({STORE['whatsapp']}) so we can confirm your order.\n"
                  "If money left your M-Pesa but the order isn't confirmed, don't pay again. "
                  "Send us the confirmation code and we'll sort it out.",
        "related": ["payment", "contact"],
    },
    {
        "id": "returns", "title": "Returns", "menu": True,
        "strong": ["return", "returning", "exchange", "wrong item", "damaged",
                   "broken", "expired", "rudisha"],
        "weak": ["wrong"],
        "answer": "Items can be returned within 7 days of purchase.\n"
                  "Bring the item and your receipt to any branch, or contact us if it was delivered.",
        "related": ["refunds", "complaints", "branches"],
    },
    {   # CHECK
        "id": "refunds", "title": "Refunds",
        "strong": ["refund", "money back", "reversal", "reverse payment"],
        "weak": ["reverse"],
        "answer": "Once a return is approved, the refund goes back the way you paid "
                  "(M-Pesa or card). Card refunds can take a few days to show.",
        "related": ["returns", "payment"],
    },
    {
        "id": "hours", "title": "Opening hours", "menu": True,
        "strong": ["hours", "opening hours", "closing time", "what time do you open",
                   "what time do you close", "are you open", "saa ngapi", "sunday", "holiday"],
        "weak": ["open", "opening", "close", "closing", "time"],
        "answer": f"We are open {STORE['hours']}.",
        "related": ["branches", "contact"],
    },
    {   # CHECK
        "id": "branches", "title": "Branches", "menu": True,
        "strong": ["branch", "branches", "near me", "nearest", "directions",
                   "where are you", "address"],
        "weak": ["store", "shop", "location"],
        "answer": "Ask us for the branch nearest you, or check the store locator on our website.\n"
                  f"You can also call {STORE['phone']} for directions.",
        "related": ["hours", "stock"],
    },
    {   # CHECK
        "id": "how_to_order", "title": "How to order",
        "strong": ["how to order", "place an order", "place order", "shop online",
                   "order online", "agiza", "nunua"],
        "weak": ["order", "buy", "online"],
        "answer": "1. Add items to your cart in our online shop, or WhatsApp us your list.\n"
                  "2. Choose delivery or pick-up.\n"
                  "3. Pay with M-Pesa or card. You'll get a confirmation SMS.",
        "related": ["payment", "delivery", "account"],
    },
    {   # CHECK
        "id": "offers", "title": "Offers & promotions", "menu": True,
        "strong": ["offer", "offers", "promo", "promotion", "discount", "sale",
                   "deal", "punguzo"],
        "weak": ["cheap", "price", "bei"],
        "answer": "Our weekly offers are posted on our website and social pages every Monday. "
                  "Loyalty members also get extra discounts.",
        "related": ["loyalty", "vouchers"],
    },
    {   # CHECK
        "id": "loyalty", "title": "Loyalty points",
        "strong": ["loyalty", "points", "rewards", "redeem", "membership"],
        "weak": ["member"],
        "answer": "Join our loyalty programme free at any till with your phone number.\n"
                  "You earn points on every purchase and can redeem them at checkout.",
        "related": ["offers", "account"],
    },
    {
        "id": "stock", "title": "Product availability",
        "strong": ["in stock", "out of stock", "available", "availability",
                   "do you have", "do you sell", "stock"],
        "weak": ["product", "item"],
        "answer": f"Stock changes daily per branch. Send the product name and your branch on "
                  f"WhatsApp ({STORE['whatsapp']}) and we'll check for you.",
        "related": ["branches", "how_to_order"],
    },
    {   # CHECK
        "id": "vouchers", "title": "Gift vouchers",
        "strong": ["voucher", "gift card", "gift voucher", "coupon"],
        "weak": ["gift"],
        "answer": "Gift vouchers are available at all branches and can be used in store or online.",
        "related": ["payment", "offers"],
    },
    {
        "id": "bulk_orders", "title": "Bulk & business orders",
        "strong": ["bulk", "wholesale", "corporate", "large order", "jumla"],
        "weak": ["business", "event", "office", "school"],
        "answer": f"For bulk, office or event orders, email {STORE['email']} with your list "
                  "and delivery date and our team will send a quote.",
        "related": ["delivery_areas", "contact"],
    },
    {
        "id": "account", "title": "My account",
        "strong": ["account", "login", "log in", "sign in", "password", "register",
                   "sign up", "forgot password", "profile"],
        "weak": ["forgot"],
        "answer": "Use \"Forgot password\" on the login page to reset your password.\n"
                  "To change your phone number or delete your account, talk to our team.",
        "related": ["contact", "loyalty"],
    },
    {
        "id": "complaints", "title": "Complaints & feedback", "menu": True, "action": "handoff",
        "strong": ["complaint", "complain", "feedback", "bad service", "rude",
                   "unhappy", "lalamiko", "disappointed"],
        "weak": ["problem", "issue"],
        "answer": "We're sorry about that. Leave your details below and a member of our team "
                  "will get back to you within one working day.",
        "related": ["returns", "refunds"],
    },
    {
        "id": "contact", "title": "Talk to a person", "menu": True, "action": "handoff",
        "strong": ["contact", "agent", "human", "real person", "customer care",
                   "customer service", "speak to", "talk to", "call me", "whatsapp", "email"],
        "weak": ["call", "phone", "number", "help"],
        "answer": f"Phone: {STORE['phone']}\nWhatsApp: {STORE['whatsapp']}\n"
                  f"Email: {STORE['email']}\n"
                  "Or leave a message below and we'll contact you.",
        "related": ["complaints", "hours"],
    },
    {
        "id": "careers", "title": "Jobs at Soko Bora",
        "strong": ["job", "jobs", "career", "careers", "vacancy", "hiring",
                   "internship", "kazi"],
        "weak": ["employment", "work"],
        "answer": f"Open positions are posted on our website. You can also email your CV to {STORE['email']}.",
        "related": ["contact"],
    },
    {
        "id": "shop", "title": "Shop online", "menu": True, "link": "/shop.html",
        "strong": ["catalog", "catalogue", "price list", "prices", "products list", "online shop", "browse"],
        "weak": ["shop", "cart", "buy"],
        "answer": "You can browse our products, add them to a cart and place your order in our online shop.",
        "related": ["payment", "delivery", "track_order"],
    },
    # Small talk: only used when nothing else matches
    {
        "id": "greeting", "title": "Hello", "smalltalk": True,
        "strong": ["hi", "hello", "hey", "habari", "jambo", "mambo", "sasa",
                   "good morning", "good afternoon", "good evening"],
        "weak": [],
        "answer": "Hello! How can I help you today? Pick a topic below or type your question.",
        "related": [],
    },
    {
        "id": "thanks", "title": "Thanks", "smalltalk": True,
        "strong": ["thanks", "thank you", "asante", "bye", "goodbye", "kwaheri"],
        "weak": [],
        "answer": "You're welcome! Thank you for shopping with Soko Bora.",
        "related": [],
    },
]

DEFAULT_RESPONSE = ("Sorry, I don't have an answer for that yet. "
                    "Try one of the topics below, or tap \"Talk to a person\".")
CLARIFY_RESPONSE = "I want to get this right. Which of these did you mean?"

# ---------------------------------------------------------------------------
# Kiswahili. Written by an AI: please ask a Swahili speaker to check these.
# ---------------------------------------------------------------------------
SW_DEFAULT = "Samahani, bado sina jibu la hilo. Jaribu mada hapa chini, au bonyeza \"Zungumza na mtu\"."
SW_CLARIFY = "Nataka kukusaidia vizuri. Ulimaanisha ipi kati ya hizi?"
SW_TITLES = {
    "delivery": "Uwasilishaji", "delivery_areas": "Maeneo na gharama", "track_order": "Fuatilia agizo",
    "payment": "Malipo", "mpesa": "Kulipa kwa M-Pesa", "returns": "Kurudisha bidhaa",
    "refunds": "Kurudishiwa pesa", "hours": "Saa za kufungua", "branches": "Matawi",
    "how_to_order": "Jinsi ya kuagiza", "offers": "Ofa", "loyalty": "Pointi za uaminifu",
    "stock": "Upatikanaji wa bidhaa", "vouchers": "Vocha za zawadi", "bulk_orders": "Oda kubwa",
    "account": "Akaunti yangu", "complaints": "Malalamiko", "contact": "Zungumza na mtu",
    "careers": "Kazi", "shop": "Duka la mtandaoni", "greeting": "Habari", "thanks": "Asante",
}
SW_ANSWERS = {
    "delivery": "Uwasilishaji wa kawaida huchukua siku 3-5.\nUtapata SMS agizo lako likiondoka dukani na rider akiwa karibu.",
    "delivery_areas": "Tunawasilisha ndani ya Nairobi na miji jirani.\nGharama ya uwasilishaji huonyeshwa kabla ya kulipa.",
    "track_order": "Weka namba ya agizo lako na tarakimu 4 za mwisho za simu uliyotumia kuagiza, nitaliangalia.",
    "payment": "Tunapokea M-Pesa (Pochi la Biashara), Visa na Mastercard.",
    "mpesa": f"Lipa kwa M-Pesa Pochi la Biashara: tuma pesa kwa {STORE['pochi']}.\n"
             f"Baada ya kulipa, tutumie namba ya agizo na msimbo wa uthibitisho wa M-Pesa kupitia WhatsApp ({STORE['whatsapp']}) ili tuthibitishe agizo lako.\n"
             "Kama pesa zimetoka lakini agizo halijathibitishwa, usilipe tena. Tutumie msimbo wa uthibitisho tutalishughulikia.",
    "returns": "Bidhaa zinaweza kurudishwa ndani ya siku 7 tangu ununuzi.\nLeta bidhaa na risiti yako kwenye tawi lolote, au wasiliana nasi kama uliletewa.",
    "refunds": "Kurudishiwa pesa kukikubaliwa, pesa hurudi kwa njia uliyolipa (M-Pesa au kadi). Malipo ya kadi yanaweza kuchukua siku chache kuonekana.",
    "hours": f"Tunafungua {STORE['hours_sw']}.",
    "branches": f"Tuulize tawi lililo karibu nawe, au tumia ramani ya maduka kwenye tovuti yetu.\nPia unaweza kupiga simu {STORE['phone']} kwa maelekezo.",
    "how_to_order": "1. Weka bidhaa kwenye kikapu kwenye duka letu la mtandaoni, au tutumie orodha yako kwa WhatsApp.\n2. Chagua kuletewa au kuchukua dukani.\n3. Lipa kwa M-Pesa au kadi. Utapata SMS ya uthibitisho.",
    "offers": "Ofa zetu za wiki huwekwa kwenye tovuti na mitandao yetu kila Jumatatu. Wanachama wa uaminifu pia hupata punguzo zaidi.",
    "loyalty": "Jiunge na mpango wetu wa uaminifu bure kwenye kaunta yoyote kwa namba yako ya simu.\nUnapata pointi kila unaponunua na unaweza kuzitumia ukilipa.",
    "stock": f"Bidhaa zilizopo hubadilika kila siku kwa kila tawi. Tutumie jina la bidhaa na tawi lako kwa WhatsApp ({STORE['whatsapp']}) tutakuangalia.",
    "vouchers": "Vocha za zawadi zinapatikana kwenye matawi yote na zinaweza kutumika dukani au mtandaoni.",
    "bulk_orders": f"Kwa oda kubwa za ofisi au matukio, tuma barua pepe {STORE['email']} ukiwa na orodha na tarehe ya kuletewa, timu yetu itakutumia bei.",
    "account": "Tumia \"Forgot password\" kwenye ukurasa wa kuingia kubadilisha nenosiri.\nKubadilisha namba ya simu au kufuta akaunti, zungumza na timu yetu.",
    "complaints": "Pole kwa hilo. Acha maelezo yako hapa chini na mmoja wa timu yetu atawasiliana nawe ndani ya siku moja ya kazi.",
    "contact": f"Simu: {STORE['phone']}\nWhatsApp: {STORE['whatsapp']}\nBarua pepe: {STORE['email']}\nAu acha ujumbe hapa chini tutawasiliana nawe.",
    "careers": f"Nafasi za kazi huwekwa kwenye tovuti yetu. Unaweza pia kutuma CV yako kwa {STORE['email']}.",
    "shop": "Unaweza kuangalia bidhaa zetu, kuziweka kwenye kikapu na kuagiza kwenye duka letu la mtandaoni.",
    "greeting": "Habari! Naweza kukusaidiaje leo? Chagua mada hapa chini au andika swali lako.",
    "thanks": "Karibu! Asante kwa kununua Soko Bora.",
}
SW_HINTS = {"habari", "jambo", "mambo", "asante", "bei", "lipa", "naomba", "nataka", "agizo",
            "kuagiza", "msaada", "pesa", "saa", "kwaheri", "mtu", "bidhaa", "rudisha", "malipo"}
