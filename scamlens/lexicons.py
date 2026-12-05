"""Keyword lexicons for the ScamLens deterministic pre-screener.

Imported by scamlens/prescreen.py (names must stay exact). All entries are
lowercase; prescreen.py matches them case-insensitively with word boundaries.
Covers English, Hinglish, and Tamil transliteration (Tanglish) phrasing seen
in common Indian scam messages (fake KYC, UPI collect-request, digital
arrest, fake job offers).
"""

# Pressure / manufactured urgency: English + Hinglish + Tamil transliteration.
URGENCY = [
    # English
    "urgent",
    "urgently",
    "immediately",
    "immediate action",
    "act now",
    "right now",
    "account blocked",
    "blocked within",
    "within 24 hours",
    "within 2 hours",
    "will be suspended",
    "will be deactivated",
    "will be disconnected",
    "power cut",
    "sim will be blocked",
    "legal action",
    "arrest warrant",
    "last chance",
    "final notice",
    "final warning",
    "expires today",
    "today only",
    "limited time",
    "hurry",
    "don't delay",
    "do not delay",
    "asap",
    "at once",
    # Hinglish
    "turant",
    "turant karo",
    "abhi",
    "abhi karo",
    "jaldi",
    "jaldi karo",
    "foran",
    # Tamil transliteration (Tanglish): udane/udanae = immediately,
    # avasaram = urgency/emergency, seekiram = quickly
    "udane",
    "udanae",
    "avasaram",
    "seekiram",
]

# Impersonated authorities / institutions scammers pose as.
AUTHORITY = [
    "rbi",
    "reserve bank",
    "cbi",
    "police",
    "cyber police",
    "customs",
    "income tax",
    "income-tax",
    "enforcement directorate",
    "ed officer",
    "bank manager",
    "kyc department",
    "digital arrest",
    "cyber crime",
    "cybercrime",
    "court",
    "supreme court",
    "high court",
    "narcotics",
    "trai",
    "sebi",
    "government of india",
    "govt of india",
    "ministry of",
    "interpol",
    "officer",
    "fedex",
    "dhl",
    "india post",
    "electricity board",
    "telecom department",
]

# Money / credential extraction cues.
PAYMENT = [
    "otp",
    "cvv",
    "upi",
    "upi pin",
    "atm pin",
    "collect request",
    "pay now",
    "refund",
    "processing fee",
    "registration fee",
    "advance payment",
    "account verify",
    "verify your account",
    "share otp",
    "enter otp",
    "card number",
    "bank details",
    "approve the request",
    "payment link",
    "anydesk",
    "teamviewer",
    "quicksupport",
    "rustdesk",
    "screen share",
    "install app",
    "download apk",
]

# Isolation tactics: stop the victim asking for help or hanging up.
SECRECY = [
    "do not tell",
    "don't tell",
    "tell no one",
    "keep secret",
    "keep this confidential",
    "keep it confidential",
    "do not disconnect",
    "don't disconnect",
    "don't cut",
    "stay on the line",
    "stay on video",
    "do not inform",
    "don't inform",
    # Tamil transliteration: maatram = only/merely (as in "don't cut the phone"),
    # yarukkum solladha = don't tell anyone, veliya solladha = don't tell
    # outside, cut pannadha = don't cut (the call), ragasiyam = secret
    "maatram",
    "yarukkum solladha",
    "veliya solladha",
    "cut pannadha",
    "ragasiyam",
]

# Too-good-to-be-true lures.
OFFERS = [
    "lottery",
    "prize",
    "cashback",
    "work from home",
    "part-time job",
    "double your money",
    "winner",
    "you have won",
    "you've won",
    "free gift",
    "earn from home",
    "no investment",
    "easy money",
    "data entry",
    "part time",
    "work-from-home",
    "telegram task",
    "like videos",
    "daily income",
    "guaranteed return",
    "claim your reward",
]

# High-value Indian & global brands targeted by phishing URLs:
# brand keyword -> tuple of official registrable root domains.
OFFICIAL_BRAND_DOMAINS = {
    "sbi": ("sbi.co.in", "onlinesbi.sbi", "onlinesbi.com"),
    "hdfc": ("hdfcbank.com", "hdfc.com"),
    "icici": ("icicibank.com",),
    "axis": ("axisbank.com",),
    "kotak": ("kotak.com",),
    "paytm": ("paytm.com",),
    "phonepe": ("phonepe.com",),
    "gpay": ("pay.google.com", "google.com"),
    "rbi": ("rbi.org.in",),
    "uidai": ("uidai.gov.in",),
    "aadhaar": ("uidai.gov.in",),
    "epfo": ("epfindia.gov.in",),
    "irctc": ("irctc.co.in",),
    "indiapost": ("indiapost.gov.in",),
    "fedex": ("fedex.com",),
    "amazon": ("amazon.in", "amazon.com"),
    "flipkart": ("flipkart.com",),
}

HIGH_RISK_TLDS = frozenset({
    "xyz", "top", "click", "loan", "buzz", "tk", "ml", "ga", "cf", "gq",
    "cfd", "icu", "shop", "online", "site", "info", "live", "vip", "win",
})
