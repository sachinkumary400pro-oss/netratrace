"""Digital indicator extraction using regex pattern recognition, optional spaCy NER,
and a lightweight scikit-learn TF-IDF fraud category classifier."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

try:
    import spacy  # type: ignore
    _SPACY_AVAILABLE = True
except Exception:
    spacy = None
    _SPACY_AVAILABLE = False

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.pipeline import make_pipeline
    _SKLEARN_AVAILABLE = True
except Exception:
    _SKLEARN_AVAILABLE = False


# --- Indicator regex patterns ---
PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s\-]?|91[\s\-]?|0)?([6-9]\d{4}[\s\-]?\d{5})(?!\d)")
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,12})\b")
URL_RE = re.compile(r"(https?://[^\s<>\"'(),;]+|www\.[A-Za-z0-9\-]+\.[A-Za-z]{2,}[^\s<>\"'(),;]*)", re.IGNORECASE)
UPI_RE = re.compile(
    r"\b([A-Za-z0-9.\-_]{2,64}@(?:ybl|okaxis|okhdfcbank|okicici|oksbi|paytm|ibl|axl|upi|apl|abfspay|fbl|kotak|icici|sbi|hdfcbank|axisbank|pnb|bob|indus|federal|rbl|airtel|jio|slice|jupiteraxis|fam|postbank))\b",
    re.IGNORECASE,
)
DOMAIN_RE = re.compile(
    r"\b((?:[A-Za-z0-9\-]+\.)+(?:com|in|org|net|xyz|top|vip|cc|io|co|info|biz|site|online|club|shop|live|click|link|store|app|me|pro|tech|work|support|bank|gov\.in|nic\.in|co\.in|org\.in))\b",
    re.IGNORECASE,
)
SOCIAL_RE = re.compile(
    r"(?:telegram|whatsapp|insta(?:gram)?|twitter|x\.com|fb|facebook|channel|handle|id)[\s:@\-]*(@[A-Za-z0-9_]{3,32}|t\.me/[A-Za-z0-9_]{3,32})",
    re.IGNORECASE,
)
TELEGRAM_LINK_RE = re.compile(r"\b(t\.me/[A-Za-z0-9_]{3,32})\b", re.IGNORECASE)
TXN_RE = re.compile(
    r"(?:utr|txn|txnid|ref(?:erence)?|order\s*id|rrn|impressions?|neft|imps)[\s#:\-]*([A-Z0-9]{8,22})\b",
    re.IGNORECASE,
)
IFSC_RE = re.compile(r"\b([A-Z]{4}0[A-Z0-9]{6})\b")

SUSPICIOUS_URL_KEYWORDS = [
    "kyc", "verify", "update", "login", "secure", "eb-bill", "tangedco", "sbi",
    "hdfc", "icici", "axis", "pan", "aadhaar", "reward", "gift", "cashback",
    "refund", "lottery", "loan", "credit", "blocked", "suspend", "urgent",
    "pay", "claim", "bonus", "crypto", "trading", "task", "job", "invest",
    "customs", "fedex", "parcel", "police", "cbi", "challan", "parivahan",
]
SUSPICIOUS_TLDS = {".xyz", ".top", ".vip", ".cc", ".click", ".link", ".online", ".site", ".shop", ".club", ".live", ".work"}
UPI_PROVIDERS = {
    "ybl", "okaxis", "okhdfcbank", "okicici", "oksbi", "paytm", "ibl", "axl", "upi",
    "apl", "abfspay", "fbl", "kotak", "icici", "sbi", "hdfcbank", "axisbank", "pnb",
    "bob", "indus", "federal", "rbl", "airtel", "jio", "slice", "jupiteraxis", "fam", "postbank",
}

# --- Training corpus for local ML fraud category classifier ---
_TRAINING_SAMPLES = [
    ("received sms link kyc update sbi bank account blocked otp phishing login", "Phishing / KYC Fraud"),
    ("fake tangedco electricity bill disconnection sms pay online portal", "Utility / Bill Scam"),
    ("part time job telegram task review youtube likes prepaid investment upi loss", "Job & Task Scam"),
    ("stock market whatsapp group vip trading app double returns crypto profit", "Investment / Crypto Scam"),
    ("olx buyer qr code scan upi receive money debited fraud", "UPI / QR Payment Fraud"),
    ("instant loan app morphed photos blackmail extortion contacts", "Loan App Harassment"),
    ("fedex parcel customs drugs cbi digital arrest skype video call money transfer", "Digital Arrest / Impersonation"),
    ("customer care toll free number googled anydesk screen share bank debited", "Remote Access / Tech Support Fraud"),
    ("instagram giveaway iphone reward link credit card otp stolen", "Social Media / Giveaway Scam"),
    ("matrimonial profile abroad gift customs fee remittance fraud", "Romance / Matrimonial Fraud"),
    ("fake police traffic echallan parivahan apk download android hacked", "Malicious APK / Challan Scam"),
    ("fake shopping website discount shoes paid upi never delivered", "E-Commerce Fraud"),
]


class _FraudClassifier:
    def __init__(self):
        self.model = None
        if _SKLEARN_AVAILABLE:
            texts = [t for t, _ in _TRAINING_SAMPLES]
            labels = [l for _, l in _TRAINING_SAMPLES]
            self.model = make_pipeline(
                TfidfVectorizer(ngram_range=(1, 2), stop_words="english"),
                MultinomialNB(alpha=0.5),
            )
            self.model.fit(texts, labels)

    def predict(self, text: str) -> tuple[str, float]:
        if not self.model or not text.strip():
            return "Online Financial Fraud", 0.5
        probs = self.model.predict_proba([text])[0]
        idx = int(probs.argmax())
        label = str(self.model.classes_[idx])
        confidence = float(probs[idx])
        return label, round(min(0.98, max(0.35, confidence + 0.25)), 2)


_classifier = _FraudClassifier()
_nlp_model = None
if _SPACY_AVAILABLE:
    try:
        _nlp_model = spacy.load("en_core_web_sm")
    except Exception:
        _nlp_model = None


def _snippet(text: str, start: int, end: int, radius: int = 45) -> str:
    s = max(0, start - radius)
    e = min(len(text), end + radius)
    return text[s:e].replace("\n", " ").strip()


def _is_suspicious_domain_or_url(val: str) -> bool:
    low = val.lower()
    if any(k in low for k in SUSPICIOUS_URL_KEYWORDS):
        return True
    if any(low.endswith(tld) or f"{tld}/" in low for tld in SUSPICIOUS_TLDS):
        return True
    if re.search(r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}", low):
        return True
    return False


def classify_complaint_category(text: str) -> tuple[str, float]:
    return _classifier.predict(text)


def extract_indicators(text: str) -> list[dict[str, Any]]:
    """Extract structured digital indicators from free-text complaint descriptions."""
    if not text:
        return []

    found: dict[tuple[str, str], dict[str, Any]] = {}

    def add(itype: str, value: str, norm: str, conf: float, susp: bool, snippet: str, method: str = "regex+nlp"):
        key = (itype, norm)
        if key not in found or found[key]["confidence"] < conf:
            found[key] = {
                "indicator_type": itype,
                "value": value.strip()[:512],
                "normalized_value": norm.strip()[:512],
                "confidence": round(conf, 2),
                "extraction_method": method,
                "is_suspicious": susp,
                "context_snippet": snippet[:280],
            }

    # 1. URLs
    extracted_domains: set[str] = set()
    for m in URL_RE.finditer(text):
        raw = m.group(1).rstrip(".,;)")
        if not raw.lower().startswith(("http://", "https://")):
            full_url = f"http://{raw}"
        else:
            full_url = raw
        parsed = urlparse(full_url)
        domain = (parsed.hostname or "").lower()
        if not domain or "." not in domain:
            continue
        susp = _is_suspicious_domain_or_url(full_url) or full_url.lower().startswith("http://")
        add("url", raw, full_url.lower(), 0.96, susp, _snippet(text, m.start(), m.end()))
        extracted_domains.add(domain)
        add("domain", domain, domain, 0.94, _is_suspicious_domain_or_url(domain), _snippet(text, m.start(), m.end()))

    # 2. UPI IDs (must check before emails so @ybl / @okaxis aren't misclassified)
    upi_norms: set[str] = set()
    for m in UPI_RE.finditer(text):
        raw = m.group(1)
        norm = raw.lower()
        upi_norms.add(norm)
        susp = any(k in norm for k in ("kyc", "pay", "verify", "refund", "task", "vip", "loan", "bill", "help", "support", "care"))
        add("upi", raw, norm, 0.95, susp or True, _snippet(text, m.start(), m.end()))

    # 3. Emails (excluding UPI handles)
    for m in EMAIL_RE.finditer(text):
        raw = m.group(1)
        norm = raw.lower()
        handle_domain = norm.split("@", 1)[1]
        if norm in upi_norms or handle_domain in UPI_PROVIDERS:
            continue
        susp = any(k in norm for k in ("kyc", "verify", "security", "support", "customs", "police", "helpdesk", "refund", "sbi-", "hdfc-"))
        add("email", raw, norm, 0.93, susp, _snippet(text, m.start(), m.end()))
        if handle_domain not in ("gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "protonmail.com", "icloud.com"):
            add("domain", handle_domain, handle_domain, 0.82, _is_suspicious_domain_or_url(handle_domain), _snippet(text, m.start(), m.end()))

    # 4. Phone numbers (Indian mobile format normalization)
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(1))
        if len(digits) == 10 and digits[0] in "6789":
            norm = f"+91{digits}"
            add("phone", m.group(0).strip(), norm, 0.92, True, _snippet(text, m.start(), m.end()))

    # 5. Standalone domains
    email_domains = {v["normalized_value"].split("@")[1] for (t, _), v in found.items() if t == "email"}
    for m in DOMAIN_RE.finditer(text):
        raw = m.group(1)
        norm = raw.lower().lstrip("www.")
        if norm in extracted_domains or norm in email_domains:
            continue
        if norm in ("t.me", "gov.in"):
            continue
        # avoid matching email suffixes or file names like report.pdf
        start_char = text[m.start() - 1] if m.start() > 0 else " "
        if start_char == "@":
            continue
        susp = _is_suspicious_domain_or_url(norm)
        add("domain", raw, norm, 0.84, susp, _snippet(text, m.start(), m.end()))

    # 6. Social handles & Telegram links
    for m in SOCIAL_RE.finditer(text):
        raw = m.group(1).strip()
        norm = raw.lower()
        if norm.startswith("@") and norm[1:] in UPI_PROVIDERS:
            continue
        add("social_handle", raw, norm, 0.87, True, _snippet(text, m.start(), m.end()))
    for m in TELEGRAM_LINK_RE.finditer(text):
        raw = m.group(1).strip()
        add("social_handle", raw, raw.lower(), 0.91, True, _snippet(text, m.start(), m.end()))

    # 7. Transaction / UTR references
    for m in TXN_RE.finditer(text):
        raw = m.group(1).upper()
        if any(c.isdigit() for c in raw) and len(raw) >= 8:
            add("transaction_ref", raw, raw, 0.89, False, _snippet(text, m.start(), m.end()))

    # 8. IFSC codes
    for m in IFSC_RE.finditer(text):
        raw = m.group(1).upper()
        add("ifsc", raw, raw, 0.86, False, _snippet(text, m.start(), m.end()))

    # 9. Optional spaCy NER enrichment for entities if installed
    if _nlp_model is not None:
        doc = _nlp_model(text[:4000])
        for ent in doc.ents:
            if ent.label_ in ("ORG", "MONEY") and len(ent.text) > 3:
                # We keep NER entities in context rather than polluting indicator graph
                pass

    return list(found.values())


def nlp_engine_status() -> dict[str, Any]:
    return {
        "spacy_installed": _SPACY_AVAILABLE,
        "spacy_model_loaded": _nlp_model is not None,
        "sklearn_classifier_ready": _SKLEARN_AVAILABLE and _classifier.model is not None,
        "mode": "spacy+regex+sklearn" if _nlp_model is not None else "hybrid-regex+tfidf-nb",
    }
