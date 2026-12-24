"""Configurable, explainable rule-based fraud risk assessment engine.

Note: Risk scores are preliminary investigative prioritization assessments,
NOT proof of criminal activity or individual guilt.
"""

from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session
from app.db.models import SystemSetting

RISK_CONFIG_KEY = "risk_engine_config"

DEFAULT_RISK_CONFIG: dict[str, Any] = {
    "weights": {
        "suspicious_url": 24.0,
        "upi_indicator": 14.0,
        "phone_indicator": 10.0,
        "social_handle": 10.0,
        "email_suspicious": 8.0,
        "transaction_ref": 5.0,
        "shared_indicator_bonus": 16.0,
        "high_financial_loss": 15.0,
        "medium_financial_loss": 8.0,
        "urgency_keywords": 12.0,
        "no_https": 18.0,
        "invalid_ssl": 16.0,
        "login_form": 18.0,
        "payment_form": 16.0,
        "suspicious_tld": 14.0,
        "redirect_anomaly": 10.0,
    },
    "thresholds": {
        "LOW": 0.0,
        "MEDIUM": 30.0,
        "HIGH": 55.0,
        "CRITICAL": 78.0,
    },
}

URGENCY_KEYWORDS = [
    "urgent", "blocked", "suspended", "disconnect", "arrest", "warrant", "cbi",
    "customs", "immediately", "24 hours", "otp", "kyc", "anydesk", "teamviewer",
    "apk", "double", "guaranteed return", "prepaid task", "police case", "freeze",
]


def get_risk_config(db: Session) -> dict[str, Any]:
    setting = db.query(SystemSetting).filter(SystemSetting.key == RISK_CONFIG_KEY).first()
    if not setting or not isinstance(setting.value, dict):
        return {
            "weights": dict(DEFAULT_RISK_CONFIG["weights"]),
            "thresholds": dict(DEFAULT_RISK_CONFIG["thresholds"]),
        }
    merged_weights = dict(DEFAULT_RISK_CONFIG["weights"])
    merged_weights.update(setting.value.get("weights", {}))
    merged_thresholds = dict(DEFAULT_RISK_CONFIG["thresholds"])
    merged_thresholds.update(setting.value.get("thresholds", {}))
    return {"weights": merged_weights, "thresholds": merged_thresholds}


def classify_score(score: float, thresholds: dict[str, float]) -> str:
    if score >= float(thresholds.get("CRITICAL", 78.0)):
        return "CRITICAL"
    if score >= float(thresholds.get("HIGH", 55.0)):
        return "HIGH"
    if score >= float(thresholds.get("MEDIUM", 30.0)):
        return "MEDIUM"
    return "LOW"


def score_complaint(
    description: str,
    indicators: list[dict[str, Any]],
    loss_amount_inr: float,
    shared_indicator_count: int = 0,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = config or DEFAULT_RISK_CONFIG
    w = cfg["weights"]
    th = cfg["thresholds"]

    score = 0.0
    reasons: list[dict[str, Any]] = []

    def add_reason(rule: str, points: float, detail: str, evidence: str | None = None):
        nonlocal score
        if points <= 0:
            return
        score += points
        reasons.append({
            "rule": rule,
            "points": round(points, 1),
            "detail": detail,
            "evidence": evidence,
        })

    urls = [i for i in indicators if i["indicator_type"] == "url"]
    susp_urls = [i for i in urls if i.get("is_suspicious")]
    upis = [i for i in indicators if i["indicator_type"] == "upi"]
    phones = [i for i in indicators if i["indicator_type"] == "phone"]
    handles = [i for i in indicators if i["indicator_type"] == "social_handle"]
    susp_emails = [i for i in indicators if i["indicator_type"] == "email" and i.get("is_suspicious")]
    txns = [i for i in indicators if i["indicator_type"] == "transaction_ref"]

    if susp_urls:
        add_reason(
            "Suspicious URL Pattern",
            float(w.get("suspicious_url", 24.0)) * min(1.5, 1.0 + 0.25 * (len(susp_urls) - 1)),
            f"Detected {len(susp_urls)} suspicious URL(s) matching phishing/fraud heuristics.",
            susp_urls[0]["value"],
        )
    elif urls:
        add_reason(
            "External URL Referenced",
            float(w.get("suspicious_url", 24.0)) * 0.4,
            f"Complaint references {len(urls)} external URL(s) requiring verification.",
            urls[0]["value"],
        )

    if upis:
        add_reason(
            "UPI Payment Identifier",
            float(w.get("upi_indicator", 14.0)) * min(1.5, 1.0 + 0.25 * (len(upis) - 1)),
            f"Extracted {len(upis)} UPI identifier(s) linked to payment flow.",
            upis[0]["value"],
        )

    if phones:
        add_reason(
            "Contact Phone Number",
            float(w.get("phone_indicator", 10.0)) * min(1.4, 1.0 + 0.2 * (len(phones) - 1)),
            f"Extracted {len(phones)} Indian mobile number(s) for cross-case correlation.",
            phones[0]["normalized_value"],
        )

    if handles:
        add_reason(
            "Social / Messaging Handle",
            float(w.get("social_handle", 10.0)),
            f"Found {len(handles)} Telegram/social handle(s) commonly used in scam coordination.",
            handles[0]["value"],
        )

    if susp_emails:
        add_reason(
            "Suspicious Email Address",
            float(w.get("email_suspicious", 8.0)),
            f"Found {len(susp_emails)} suspicious sender/contact email address(es).",
            susp_emails[0]["value"],
        )

    if txns:
        add_reason(
            "Transaction Reference Captured",
            float(w.get("transaction_ref", 5.0)),
            f"Contains {len(txns)} UTR/transaction reference(s) useful for financial trail tracing.",
            txns[0]["value"],
        )

    if shared_indicator_count > 0:
        add_reason(
            "Cross-Complaint Indicator Overlap",
            float(w.get("shared_indicator_bonus", 16.0)) * min(1.5, 1.0 + 0.2 * (shared_indicator_count - 1)),
            f"{shared_indicator_count} indicator(s) also appear in other complaints (preliminary correlation, not proof of guilt).",
            f"{shared_indicator_count} shared node(s)",
        )

    if loss_amount_inr >= 100000:
        add_reason(
            "High Financial Loss (>= ₹1,00,000)",
            float(w.get("high_financial_loss", 15.0)),
            f"Reported loss of ₹{loss_amount_inr:,.0f} exceeds high-priority threshold.",
            f"₹{loss_amount_inr:,.0f}",
        )
    elif loss_amount_inr >= 20000:
        add_reason(
            "Moderate Financial Loss (>= ₹20,000)",
            float(w.get("medium_financial_loss", 8.0)),
            f"Reported loss of ₹{loss_amount_inr:,.0f}.",
            f"₹{loss_amount_inr:,.0f}",
        )

    low_desc = description.lower()
    matched_kw = [k for k in URGENCY_KEYWORDS if k in low_desc]
    if matched_kw:
        add_reason(
            "Social Engineering / Urgency Cues",
            float(w.get("urgency_keywords", 12.0)) * min(1.3, 0.7 + 0.15 * len(matched_kw)),
            f"Detected coercive/lure terms: {', '.join(matched_kw[:5])}.",
            ", ".join(matched_kw[:5]),
        )

    final_score = round(min(100.0, score), 1)
    level = classify_score(final_score, th)
    confidence = round(min(0.95, 0.52 + 0.06 * len(reasons) + 0.03 * len(indicators)), 2)

    return {
        "risk_score": final_score,
        "risk_level": level,
        "risk_reasons": reasons,
        "confidence": confidence,
        "disclaimer": "Preliminary automated assessment for investigative prioritization only — not proof of criminal activity.",
    }


def score_website(
    is_https: bool,
    ssl_valid: bool,
    suspicious_patterns: list[str],
    has_login_form: bool,
    has_payment_form: bool,
    redirect_count: int,
    tld_suspicious: bool,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = config or DEFAULT_RISK_CONFIG
    w = cfg["weights"]
    th = cfg["thresholds"]

    score = 0.0
    reasons: list[dict[str, Any]] = []

    def add_reason(rule: str, points: float, detail: str):
        nonlocal score
        if points <= 0:
            return
        score += points
        reasons.append({"rule": rule, "points": round(points, 1), "detail": detail})

    if not is_https:
        add_reason("Missing HTTPS Encryption", float(w.get("no_https", 18.0)), "Site uses unencrypted HTTP protocol.")
    if is_https and not ssl_valid:
        add_reason("Invalid / Unverified TLS Certificate", float(w.get("invalid_ssl", 16.0)), "SSL/TLS certificate could not be verified.")
    if suspicious_patterns:
        add_reason(
            "Suspicious URL / Brand Impersonation Patterns",
            min(32.0, float(w.get("suspicious_url", 24.0)) * (0.7 + 0.2 * len(suspicious_patterns))),
            f"Matched patterns: {', '.join(suspicious_patterns[:6])}.",
        )
    if tld_suspicious:
        add_reason("High-Risk Top-Level Domain", float(w.get("suspicious_tld", 14.0)), "Domain uses a TLD frequently associated with disposable phishing pages.")
    if has_login_form:
        add_reason("Credential / Login Form Detected", float(w.get("login_form", 18.0)), "Page contains password/OTP/credential harvesting form elements.")
    if has_payment_form:
        add_reason("Payment / UPI Collection Elements", float(w.get("payment_form", 16.0)), "Page includes card, UPI, or wallet payment prompts.")
    if redirect_count >= 2:
        add_reason("Multiple Redirect Hops", float(w.get("redirect_anomaly", 10.0)), f"Observed {redirect_count} HTTP redirect hops.")

    final_score = round(min(100.0, score), 1)
    level = classify_score(final_score, th)
    return {
        "risk_score": final_score,
        "risk_level": level,
        "risk_reasons": reasons,
        "disclaimer": "Preliminary automated website risk score — manual investigator verification required before enforcement action.",
    }
