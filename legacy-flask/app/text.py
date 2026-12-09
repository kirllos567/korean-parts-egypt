"""Arabic-friendly text normalisation, search synonyms and category suggestions."""
import re

_FOLD = str.maketrans("أإآٱىةؤئ٠١٢٣٤٥٦٧٨٩", "ااااي" + "هوي0123456789")
_MARKS = re.compile("[ً-ٰٟـ]")


def normalize(value):
    """Python twin of the kp_norm() database function."""
    return " ".join(_MARKS.sub("", str(value or "").lower()).translate(_FOLD).split())


# Spellings shoppers (and the supplier list) use interchangeably.
SYNONYMS = [("ردياتير", "رياداتير", "رادياتير"), ("دركسيون", "دريكسيون"), ("تكييف", "تكيف"), ("مياه", "ميه", "مية"),
            ("فلتر", "فيلتر"), ("اكسنت", "اكسينت"), ("جتس", "جتز"), ("سيراتو", "سوراتو"), ("النترا", "الانترا"),
            ("موتور", "محرك"), ("طلمبه", "طرمبه"), ("استبليزر", "استابليزر"), ("كاتينه", "كتينه")]
_SYN = [tuple(normalize(w) for w in group) for group in SYNONYMS]


def search_terms(query):
    """[[alternatives for word 1], [alternatives for word 2], ...] - every word must match one alternative."""
    terms = []
    for word in normalize(query).split()[:8]:
        bare = word[2:] if word.startswith("ال") and len(word) > 4 else word
        options = {bare}
        for group in _SYN:
            for member in group:
                stem = member[2:] if member.startswith("ال") and len(member) > 4 else member
                if bare == stem:
                    options.update(m[2:] if m.startswith("ال") and len(m) > 4 else m for m in group)
        terms.append(sorted(options))
    return terms


# (phrases, category slug, needs review). First match wins, so order matters.
_RULES = [
    (("فلتر",), "filters", False),
    (("زيت فتيس 6", "زيت فتيس اربع", "زيت فتيس اتوماتيك", "زيت موتور"), "maintenance", False),
    (("حساس",), "sensors", False),
    (("تكيف", "تكييف", "سربنتين", "اكسبنشن"), "ac", False),
    (("فرامل", " تيل ", "طنبور", "ماستر عجل"), "brakes", False),
    (("دبرياج",), "transmission", False),
    (("كوبلن",), "transmission", True),
    (("دركسيون", "دريكسيون", "باور"), "steering", False),
    (("ردياتير", "رياداتير", "ثرموستات", "مياه", "مياة"), "cooling", False),
    (("خرطوم", "ماسورة سخن"), "cooling", True),
    (("مساعد شنطه", "كالون", "اكرة", "برابريز"), "body", False),
    (("استبليزر", "ميزان", "مقص", "مساعد", "شداد خلفي", "بليه عجل", "اكس عجل"), "suspension", False),
    (("بطاح",), "suspension", True),
    (("دينامو", "سير مجموعه"), "engine", True),
    (("قاعدة محرك", "قاعده محرك", "قاعدة موتور"), "engine", False),
    (("قاعدة فتيس",), "transmission", False),
    (("فتيس",), "transmission", True),
    (("قاعدة",), "engine", True),
    (("موبينه", "اسبراتير"), "electrical", False),
    (("صباع حراره", "عوامة", "ماكينة استوب", "سلونيد"), "electrical", True),
    (("طلمبة بنزين",), "engine", True),
    (("جوان", "اويل سيل", "كاتينة", "كتينه", "تاكيهات", "طلمبه زيت", "وش تقسيمه"), "engine", False),
    (("بلف",), "engine", True),
]
_RULES_N = [(tuple((" " if p.startswith(" ") else "") + normalize(p) + (" " if p.endswith(" ") else "") for p in ps), c, r)
            for ps, c, r in _RULES]


def suggest_category(arabic_name):
    """Return (category slug, needs_review). Unrecognised names stay unsorted and flagged."""
    name = f" {normalize(arabic_name)} "
    for phrases, slug, review in _RULES_N:
        if any(p in name for p in phrases):
            return slug, review
    return "uncategorized", True
