"""All Malayalam text. PHRASES[key] = (spoken text, text shown on screen)."""

NUM = ["പൂജ്യം", "ഒന്ന്", "രണ്ട്", "മൂന്ന്", "നാല്", "അഞ്ച്", "ആറ്", "ഏഴ്",
       "എട്ട്", "ഒമ്പത്", "പത്ത്"]

DENOM = {"1": "ഒരു", "2": "രണ്ട്", "5": "അഞ്ച്", "10": "പത്ത്", "20": "ഇരുപത്",
         "50": "അമ്പത്", "100": "നൂറ്", "200": "ഇരുനൂറ്", "500": "അഞ്ഞൂറ്",
         "2000": "രണ്ടായിരം"}

PHRASES = {}


def add(key, spoken, shown=None):
    PHRASES[key] = (spoken, shown or spoken)


for n, word in enumerate(NUM):
    add(f"num_{n}", word, str(n))

add("welcome", "നമുക്ക് പഠിക്കാം!")
add("plus", "കൂടെ", "+")
add("how_many", "ആകെ എത്ര?")
add("tap_count", "പഴങ്ങളിൽ തൊട്ട് എണ്ണൂ!")
add("try_again", "ഒന്നുകൂടി നോക്കൂ")
add("all_done", "നന്നായി ചെയ്തു! മിടുക്കൻ!")

PRAISE = ["super", "good", "very_good", "wonderful", "excellent", "well_done", "correct"]
add("super", "സൂപ്പർ!")
add("good", "കൊള്ളാം!")
add("very_good", "വളരെ നന്നായി!")
add("wonderful", "അടിപൊളി!")
add("excellent", "ഗംഭീരം!")
add("well_done", "നന്നായി ചെയ്തു!")
add("correct", "ശരിയാണ്! മിടുക്കൻ!")

for v in ["10", "20", "50", "100", "200", "500", "2000"]:
    add(f"note_{v}", f"{DENOM[v]} രൂപ നോട്ട് ടിക് ചെയ്യുക", f"{v} രൂപ നോട്ട് ടിക് ചെയ്യുക")

add("coin_50p", "അമ്പത് പൈസ നാണയം ടിക് ചെയ്യുക", "50 പൈസ നാണയം ടിക് ചെയ്യുക")
for v in ["1", "2", "5", "10", "20"]:
    add(f"coin_{v}", f"{DENOM[v]} രൂപ നാണയം ടിക് ചെയ്യുക", f"{v} രൂപ നാണയം ടിക് ചെയ്യുക")

UI = {
    "title": "നമുക്ക് പഠിക്കാം!",
    "touch": "ചിത്രത്തിൽ തൊട്ട് പഠിക്കൂ",
    "m_add": "കൂട്ടാം",
    "m_notes": "നോട്ടുകൾ",
    "m_coins": "നാണയങ്ങൾ",
    "done": "നന്നായി ചെയ്തു!",
    "again": "വീണ്ടും കളിക്കാം",
    "menu": "മെനു",
}