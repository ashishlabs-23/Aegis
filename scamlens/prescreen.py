"""Deterministic pre-screener for Aegis (stdlib only).

Implements research-backed offline detection:
1. Adversarial text normalization (zero-width chars, Unicode homoglyphs, dotted/spaced tokens)
   while preserving exact verbatim spans from the original input.
2. Offline lexical URL & brand-impersonation analysis (punycode, IP-literals, @-spoofing,
   off-domain brand keywords, Damerau-Levenshtein typosquatting, high-risk TLDs).
3. Protective-context filtering for genuine OTP/bank alerts.
4. Cialdini persuasion & compound-hook scoring (urgency, authority, payment/remote-access,
   isolation/secrecy, lures) for deterministic fallback when the LLM is unavailable.
"""
from __future__ import annotations

import re
import unicodedata

try:
    from .lexicons import (
        AUTHORITY,
        HIGH_RISK_TLDS,
        OFFERS,
        OFFICIAL_BRAND_DOMAINS,
        PAYMENT,
        SECRECY,
        URGENCY,
    )
except ImportError:  # lexicons.py owned by another worker
    URGENCY, AUTHORITY, PAYMENT, SECRECY, OFFERS = [], [], [], [], []
    OFFICIAL_BRAND_DOMAINS = {}
    HIGH_RISK_TLDS = frozenset()

# ------------------------------------------------------------------ patterns
URL_RE = re.compile(
    r"(https?://[^\s<>\"]+|www\.[^\s<>\"]+|"
    r"(?:bit\.ly|tinyurl\.com|goo\.gl|t\.co|is\.gd|ow\.ly|t\.me)[^\s<>\"]*)",
    re.IGNORECASE,
)
UPI_RE = re.compile(r"[\w.\-]{2,}@[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(\+?91[\s\-]?\d{5}[\s\-]?\d{5}|\b[6-9]\d{9}\b)")
DIGITRUN_RE = re.compile(r"\b\d{4,}\b")  # OTPs, account-ish numbers

SHORTENER_HINT = re.compile(
    r"bit\.ly|tinyurl|goo\.gl|t\.co|is\.gd|ow\.ly|rb\.gy|shorturl", re.IGNORECASE
)
OBFUSCATED_TOKEN_RE = re.compile(
    r"\b(?:o[\s.\-_]*t[\s.\-_]*p|u[\s.\-_]*p[\s.\-_]*i|k[\s.\-_]*y[\s.\-_]*c|c[\s.\-_]*v[\s.\-_]*v)\b",
    re.IGNORECASE,
)
PROTECTIVE_OTP_RE = re.compile(
    r"\b(?:do\s+not|don't|never)\s+share\b", re.IGNORECASE
)

_ZERO_WIDTH = frozenset("\u200b\u200c\u200d\ufeff\u00ad\u2060")
_HOMOGLYPHS = {
    "а": "a", "А": "A", "е": "e", "Е": "E", "о": "o", "О": "O",
    "р": "p", "Р": "P", "с": "c", "С": "C", "і": "i", "І": "I",
    "х": "x", "Х": "X", "у": "y", "У": "Y", "к": "k", "К": "K",
    "м": "m", "М": "M", "т": "t", "Т": "T", "в": "b", "В": "B",
    "н": "h", "Н": "H", "0": "0",
}


def _normalize_with_map(text: str) -> tuple[str, list[int]]:
    """Normalize text for matching while mapping each char back to original index."""
    out_chars: list[str] = []
    idx_map: list[int] = []
    for orig_i, ch in enumerate(text):
        if ch in _ZERO_WIDTH:
            continue
        mapped = _HOMOGLYPHS.get(ch)
        if mapped is None:
            norm = unicodedata.normalize("NFKC", ch)
        else:
            norm = mapped
        for nc in norm:
            out_chars.append(nc)
            idx_map.append(orig_i)
    return "".join(out_chars), idx_map


def _orig_span(text: str, idx_map: list[int], start: int, end: int) -> str:
    if not idx_map or start >= len(idx_map) or end <= start:
        return ""
    o_start = idx_map[start]
    o_end = idx_map[end - 1] + 1
    return text[o_start:o_end]


def _edit_distance(a: str, b: str) -> int:
    """Damerau-Levenshtein distance for short domain labels."""
    la, lb = len(a), len(b)
    if abs(la - lb) > 2:
        return 3
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        dp[i][0] = i
    for j in range(lb + 1):
        dp[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                dp[i][j] = min(dp[i][j], dp[i - 2][j - 2] + cost)
    return dp[la][lb]


def _extract_host(url: str) -> str:
    u = re.sub(r"^https?://", "", url.strip(), flags=re.IGNORECASE)
    u = u.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    return u.lower()


def _analyze_url(url: str) -> tuple[str, str]:
    """Return (category, detail_reason) for a URL using offline lexical analysis."""
    host_full = _extract_host(url)
    if "@" in host_full:
        return "spoofed_url", "Uses '@' in the link to disguise the real destination server."
    host = host_full.split(":", 1)[0]
    if SHORTENER_HINT.search(url):
        return "shortened_url", "Shortened links hide the real destination and are common in phishing."
    if "xn--" in host:
        return "punycode_url", "Uses Punycode (xn--) characters that can mimic legitimate domains."
    if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
        return "ip_url", "Links directly to a raw IP address instead of an official organisation domain."

    labels = [lbl for lbl in host.split(".") if lbl]
    tld = labels[-1] if labels else ""

    for brand, official_domains in OFFICIAL_BRAND_DOMAINS.items():
        if any(host == d or host.endswith("." + d) for d in official_domains):
            continue
        if brand in host:
            return (
                "brand_spoof_url",
                f"Mentions '{brand}' on an unofficial domain ({host}); real services use their official domain.",
            )
        if len(brand) >= 4:
            for lbl in labels[:-1]:
                if _edit_distance(lbl, brand) == 1:
                    return (
                        "brand_spoof_url",
                        f"Domain '{lbl}' closely mimics '{brand}' (possible typosquatting).",
                    )

    if tld in HIGH_RISK_TLDS or len(labels) >= 4:
        return (
            "suspicious_url",
            "Uses a high-risk domain extension or unusually deep subdomains common in phishing.",
        )
    return "url", "Unknown links can lead to fake login or payment pages that steal credentials."


def redact_secrets(text: str) -> str:
    """Redact sensitive digit sequences (OTPs, Aadhaar, cards) before LLM calls."""
    text = re.sub(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}(?:[\s\-]?\d{4})?\b", "[REDACTED_ID_OR_CARD]", text)
    text = re.sub(r"\b\d{4,8}\b", "[REDACTED_CODE]", text)
    return text


def _lexicon_hits(raw_text: str, norm_text: str, idx_map: list[int]) -> list[dict]:
    hits = []
    seen = set()
    protective = bool(PROTECTIVE_OTP_RE.search(norm_text))
    for category, words in (("urgency", URGENCY), ("authority", AUTHORITY),
                            ("payment", PAYMENT), ("secrecy", SECRECY),
                            ("offers", OFFERS)):
        for word in words:
            if not word:
                continue
            pattern = re.compile(r"\b" + re.escape(word) + r"\b", re.IGNORECASE)
            m = pattern.search(norm_text)
            if m and (category, word.lower()) not in seen:
                if word == "otp" and protective and "share otp" not in norm_text.lower() and "enter otp" not in norm_text.lower():
                    continue
                seen.add((category, word.lower()))
                orig_match = _orig_span(raw_text, idx_map, m.start(), m.end()) or m.group(0)
                hits.append({"kind": "lexicon", "match": orig_match, "category": category})

    # Catch spaced/dotted obfuscations like "O.T.P", "U P I", "k-y-c"
    for m in OBFUSCATED_TOKEN_RE.finditer(norm_text):
        token_clean = re.sub(r"[\s.\-_]+", "", m.group(0)).lower()
        orig_match = _orig_span(raw_text, idx_map, m.start(), m.end()) or m.group(0)
        if orig_match.lower() != token_clean:
            cat = "urgency" if token_clean == "kyc" else "payment"
            if (cat, f"obf:{token_clean}") not in seen:
                seen.add((cat, f"obf:{token_clean}"))
                hits.append({"kind": "lexicon", "match": orig_match, "category": cat})
    return hits


def prescreen(text: str) -> list[dict]:
    """Return list of hits: {"kind","match","category"} (and optional "why")."""
    hits: list[dict] = []
    norm_text, idx_map = _normalize_with_map(text)

    for m in URL_RE.finditer(norm_text):
        url_norm = m.group(0)
        url_orig = _orig_span(text, idx_map, m.start(), m.end()) or url_norm
        cat, reason = _analyze_url(url_norm)
        hits.append({"kind": "url", "match": url_orig, "category": cat, "why": reason})
    for m in UPI_RE.finditer(norm_text):
        upi_norm = m.group(0)
        if not re.match(r"^https?://", upi_norm, re.IGNORECASE):
            upi_orig = _orig_span(text, idx_map, m.start(), m.end()) or upi_norm
            hits.append({"kind": "upi", "match": upi_orig, "category": "upi_id"})
    for m in PHONE_RE.finditer(norm_text):
        phone_orig = _orig_span(text, idx_map, m.start(), m.end()) or m.group(0)
        hits.append({"kind": "phone", "match": phone_orig, "category": "phone"})

    protective = bool(PROTECTIVE_OTP_RE.search(norm_text))
    if not protective:
        for m in DIGITRUN_RE.finditer(norm_text):
            dig_orig = _orig_span(text, idx_map, m.start(), m.end()) or m.group(0)
            hits.append({"kind": "digits", "match": dig_orig, "category": "otp_or_account"})

    hits.extend(_lexicon_hits(text, norm_text, idx_map))
    return hits


# ------------------------------------------------------------- rules fallback
WEIGHTS = {"url": 25, "upi": 25, "phone": 10, "digits": 5, "lexicon": 15}
URL_CAT_WEIGHTS = {
    "spoofed_url": 40,
    "brand_spoof_url": 40,
    "punycode_url": 35,
    "ip_url": 35,
    "suspicious_url": 30,
    "shortened_url": 25,
    "url": 25,
}

CHECKLIST = [
    "Pause. Never share OTPs, bank passwords, or UPI PINs with anyone — real banks never ask.",
    "Do not click shortened or unknown links; verify through the official app or website.",
    "Call the organisation directly using a number from their official site, not one in the message.",
    "Do not send money to verify, unlock, or receive a payment — refunds never need a payment from you.",
    "If money was sent, contact your bank immediately, call 1930 (India), and report at cybercrime.gov.in.",
]

_CATEGORY_LABELS = {
    "shortened_url": "shortened link",
    "spoofed_url": "disguised link",
    "brand_spoof_url": "brand-impersonating link",
    "punycode_url": "lookalike IDN link",
    "ip_url": "raw IP link",
    "suspicious_url": "high-risk link",
    "url": "link",
    "upi_id": "UPI ID",
    "phone": "phone number",
    "otp_or_account": "OTP/account number",
    "urgency": "pressure/urgency",
    "authority": "fake authority",
    "payment": "money/payment demand",
    "secrecy": "secrecy pressure",
    "offers": "too-good offer",
}

_HOOK_TITLES = {
    "urgency": "Manufactured Urgency",
    "authority": "Authority Impersonation",
    "payment": "Payment / Credential / Remote-Access Demand",
    "secrecy": "Isolation & Secrecy",
    "offers": "Too-Good-To-Be-True Lure",
}

# Tamil templates — plain, simple, correct Tamil (kept short for reliability).
_TA_TRICK_HAS_HITS = (
    "இந்தச் செய்தி உங்களை அவசரப்படுத்தி, பணம் அனுப்பவோ, OTP அல்லது வங்கி "
    "விவரங்களைப் பகிரவோ தூண்ட முயற்சிக்கிறது. இது பொதுவான மோசடி முறை: "
    "நம்பிக்கையை உருவாக்கி, பணம் அல்லது தகவலைப் பறிக்கிறார்கள்.")
_TA_TRICK_SUSPICIOUS = (
    "இந்தச் செய்தியில் சந்தேகத்திற்கிடமான அறிகுறிகள் உள்ளன. பணம் அனுப்பவோ, "
    "OTP பகிரவோ முன், அதிகாரப்பூர்வ ஆதாரத்தில் உறுதிப்படுத்துங்கள்.")
_TA_TRICK_SAFE = (
    "இந்தச் செய்தியில் மோசடியின் தெளிவான அறிகுறிகள் தென்படவில்லை. இருந்தாலும், "
    "பணம் அல்லது OTP சம்பந்தப்பட்டால் எப்போதும் கவனமாக இருங்கள்.")


def template_ta(verdict: str, has_hits: bool) -> str:
    """Deterministic Tamil explanation matched to the verdict."""
    if has_hits or verdict == "SCAM":
        return _TA_TRICK_HAS_HITS
    if verdict == "SUSPICIOUS":
        return _TA_TRICK_SUSPICIOUS
    return _TA_TRICK_SAFE


def extract_hooks(hits: list[dict]) -> list[str]:
    """Return ordered behavioral/Cialdini hook names present in hits."""
    hooks: list[str] = []
    seen: set[str] = set()
    for h in hits:
        if h["kind"] == "lexicon":
            title = _HOOK_TITLES.get(h["category"])
            if title and title not in seen:
                seen.add(title)
                hooks.append(title)
        elif h["kind"] == "url" and h["category"] != "url":
            title = "Deceptive / Off-Domain Link"
            if title not in seen:
                seen.add(title)
                hooks.append(title)
        elif h["kind"] == "upi":
            title = "Direct UPI Transfer Target"
            if title not in seen:
                seen.add(title)
                hooks.append(title)
    return hooks


def rules_verdict(text: str, hits: list[dict]) -> dict:
    """Weighted-score + compound-hook fallback verdict when the LLM fails."""
    score = 0
    for h in hits:
        if h["kind"] == "url":
            score += URL_CAT_WEIGHTS.get(h["category"], 25)
        else:
            score += WEIGHTS.get(h["kind"], 0)

    urgency_hits = sum(
        1 for h in hits if h["kind"] == "lexicon" and h["category"] == "urgency"
    )
    if urgency_hits >= 2:
        score += 10

    hooks = extract_hooks(hits)
    # Compound Cialdini persuasion bonus when >= 2 distinct behavioral hooks co-occur
    if len(hooks) >= 2:
        score += 15

    if score >= 60:
        verdict, confidence = "SCAM", min(95, 40 + score)
    elif score >= 30:
        verdict, confidence = "SUSPICIOUS", min(95, 40 + score)
    else:
        verdict, confidence = "SAFE", min(95, 40 + score)

    seen: dict[tuple[str, str], dict] = {}
    for h in hits:
        cat = _CATEGORY_LABELS.get(h["category"], h["category"])
        key = (h["match"].strip(), cat)
        if key not in seen:
            seen[key] = {
                "phrase": h["match"].strip()[:80],
                "category": cat,
                "why": h.get("why") or _why(cat, h["kind"]),
            }
    red_flags = list(seen.values())

    if red_flags:
        phrases = "; ".join(f"{f['phrase']} ({f['category']})" for f in red_flags[:6])
        trick_en = (
            f"This interaction shows behavioral warning signs: {phrases}. "
            f"Scammers combine urgency, impersonation, or deceptive links to pressure you "
            f"into acting before you can verify independently."
        )
        trick_ta = _TA_TRICK_HAS_HITS
    elif verdict == "SUSPICIOUS":
        trick_en = (
            "This interaction has some suspicious signals but no clear scam pattern. "
            "Verify the sender through official channels before acting."
        )
        trick_ta = _TA_TRICK_SUSPICIOUS
    else:
        trick_en = (
            "No clear warning signs were found in this text. This is not proof it is "
            "genuine or safe — never share OTPs, PINs, or send money based on a message alone."
        )
        trick_ta = _TA_TRICK_SAFE

    return {
        "verdict": verdict,
        "confidence": round(confidence, 1),
        "red_flags": red_flags,
        "hooks_detected": hooks,
        "trick_en": trick_en,
        "trick_ta": trick_ta,
        "checklist": list(CHECKLIST),
        "mode": "rules",
    }


def _why(category: str, kind: str) -> str:
    reasons = {
        "shortened link": "Shortened links hide the real destination and are common in phishing.",
        "disguised link": "Uses '@' in the URL to hide the real destination server.",
        "brand-impersonating link": "Uses a trusted brand name on an unofficial domain.",
        "lookalike IDN link": "Uses Punycode characters that can visually mimic real websites.",
        "raw IP link": "Points to a raw IP address instead of an official domain.",
        "high-risk link": "Uses a high-risk domain extension or deep subdomains common in phishing.",
        "link": "Unknown links can lead to fake login/payment pages that steal credentials.",
        "UPI ID": "Payments to a stranger's UPI ID are almost impossible to reverse.",
        "phone number": "Scammers ask you to call or share details on a personal number.",
        "OTP/account number": "Never share OTPs or bank details — real banks never ask for them.",
        "pressure/urgency": "Artificial urgency ('immediately', 'last chance') stops you from thinking.",
        "fake authority": "Claims of authority (bank, police, tax office) to force compliance.",
        "money/payment demand": "Demands for payment, fees, OTPs, or remote-access apps.",
        "secrecy pressure": "Asking you to keep it secret blocks you from asking for help.",
        "too-good offer": "Prize/lottery/job offers that are too good to be true usually are.",
    }
    return reasons.get(category, f"Flagged as {category} by the deterministic pre-screener.")
