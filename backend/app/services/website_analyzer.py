"""Isolated, SSRF-safe website inspection and phishing detection engine.

Security guarantees:
- Only allows http:// and https:// schemes.
- Resolves DNS and blocks loopback, private, link-local, multicast, reserved,
  and cloud metadata IP addresses (169.254.169.254, 127.0.0.0/8, 10.0.0.0/8,
  172.16.0.0/12, 192.168.0.0/16, ::1, fc00::/7, fe80::/10, etc.).
- Validates every redirect hop against the same SSRF blocklist.
- Never submits credentials, never executes downloads, never interacts with payment forms.
- Generates a safe visual analysis preview PNG via Pillow when live rendering isn't possible.
"""

from __future__ import annotations

import ipaddress
import re
import socket
import ssl
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import User, Website
from app.services.risk_engine import get_risk_config, score_website

SUSPICIOUS_PATTERNS = [
    ("kyc", "KYC verification lure"),
    ("verify", "Account verification lure"),
    ("update", "Urgent update lure"),
    ("eb-bill", "Utility bill impersonation"),
    ("tangedco", "TANGEDCO brand impersonation"),
    ("sbi", "State Bank brand keyword"),
    ("hdfc", "HDFC Bank brand keyword"),
    ("icici", "ICICI Bank brand keyword"),
    ("axis", "Axis Bank brand keyword"),
    ("parivahan", "Parivahan / e-Challan impersonation"),
    ("challan", "Traffic challan lure"),
    ("customs", "Customs / parcel lure"),
    ("fedex", "Courier impersonation"),
    ("loan", "Instant loan lure"),
    ("reward", "Reward / giveaway lure"),
    ("cashback", "Cashback phishing lure"),
    ("refund", "Fake refund lure"),
    ("crypto", "Crypto investment lure"),
    ("trading", "VIP trading lure"),
    ("task", "Prepaid task scam pattern"),
    ("login", "Login portal path"),
    ("secure", "Deceptive 'secure' keyword"),
    ("blocked", "Account-blocked urgency"),
    ("otp", "OTP harvesting keyword"),
    (".apk", "Android APK payload reference"),
]

HIGH_RISK_TLDS = {
    ".xyz", ".top", ".vip", ".cc", ".click", ".link", ".online", ".site",
    ".shop", ".club", ".live", ".work", ".buzz", ".rest", ".tk", ".ml", ".ga",
}

BLOCKED_HOSTNAMES = {
    "localhost", "localhost.localdomain", "metadata.google.internal",
    "metadata.internal", "ip6-localhost", "ip6-loopback",
}


def normalize_url(raw_url: str) -> str:
    u = raw_url.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    return u


def _is_blocked_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return True
    return False


def validate_url_ssrf(url: str) -> tuple[bool, str, list[str]]:
    """Returns (is_safe, reason_or_ok, resolved_ips)."""
    parsed = urlparse(url)
    if parsed.scheme.lower() not in ("http", "https"):
        return False, f"Blocked scheme '{parsed.scheme}'. Only HTTP/HTTPS allowed.", []

    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "Missing hostname.", []

    if host in BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
        return False, f"Blocked internal/reserved hostname '{host}' (SSRF protection).", []

    if settings.ALLOW_PRIVATE_TARGETS:
        return True, "ok_override", []

    # Direct IP literal check
    try:
        ipaddress.ip_address(host)
        if _is_blocked_ip(host):
            return False, f"Blocked private/loopback/reserved IP '{host}' (SSRF protection).", [host]
        return True, "ok", [host]
    except ValueError:
        pass

    # DNS resolution check (only blocks when DNS actually resolves to a private/internal IP)
    ips: list[str] = []
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            addr = info[4][0]
            if addr not in ips:
                ips.append(addr)
        for ip_s in ips:
            if _is_blocked_ip(ip_s):
                return False, f"Hostname '{host}' resolves to blocked internal IP '{ip_s}' (SSRF protection).", ips
    except socket.gaierror:
        # Unresolvable demo/offline domain — do not block heuristic offline analysis
        return True, "dns_unresolved", []

    return True, "ok", ips


def _inspect_ssl(hostname: str, port: int = 443) -> tuple[bool, str | None, str | None]:
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((hostname, port), timeout=4) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                issuer_parts = []
                for item in cert.get("issuer", ()):
                    for k, v in item:
                        if k in ("organizationName", "commonName"):
                            issuer_parts.append(v)
                issuer = " / ".join(issuer_parts) if issuer_parts else "Verified CA"
                expires = cert.get("notAfter")
                return True, issuer[:200], str(expires)[:64] if expires else None
    except Exception:
        return False, None, None


def _analyze_html(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    title = (soup.title.string or "").strip()[:240] if soup.title and soup.title.string else None

    password_inputs = soup.find_all("input", attrs={"type": re.compile("password", re.I)})
    forms = soup.find_all("form")
    text_low = soup.get_text(" ", strip=True).lower()[:10000]

    has_login = bool(password_inputs) or any(
        kw in text_low for kw in ("enter otp", "sign in to continue", "verify your account", "netbanking login", "mpin")
    )
    has_payment = any(
        kw in text_low for kw in ("upi id", "card number", "cvv", "expiry date", "pay now", "scan qr", "razorpay", "processing fee")
    )
    flags: list[str] = []
    if password_inputs:
        flags.append(f"Contains {len(password_inputs)} password input field(s)")
    if forms:
        flags.append(f"Detected {len(forms)} HTML form(s) (never auto-submitted)")
    if "otp" in text_low:
        flags.append("Requests OTP / one-time passcode")
    if "urgent" in text_low or "suspended" in text_low or "blocked" in text_low:
        flags.append("Urgency / threat language detected on page")
    if "upi" in text_low or "cvv" in text_low or "card number" in text_low:
        flags.append("Payment / financial collection cues present")
    if re.search(r"\.apk\b", html, re.I):
        flags.append("References downloadable APK package")

    return {
        "page_title": title,
        "has_login_form": has_login,
        "has_payment_form": has_payment,
        "content_flags": flags,
    }


def _generate_preview_image(website_data: dict[str, Any]) -> str:
    """Create a clean, labeled forensic visual inspection card (PNG) using Pillow."""
    W, H = 960, 520
    img = Image.new("RGB", (W, H), (7, 14, 31))
    draw = ImageDraw.Draw(img)

    try:
        font_lg = ImageFont.truetype("arial.ttf", 26)
        font_md = ImageFont.truetype("arial.ttf", 17)
        font_sm = ImageFont.truetype("arial.ttf", 14)
    except Exception:
        font_lg = ImageFont.load_default()
        font_md = ImageFont.load_default()
        font_sm = ImageFont.load_default()

    risk_level = website_data["risk_level"]
    accent = (239, 68, 68) if risk_level == "CRITICAL" else (
        (245, 158, 11) if risk_level == "HIGH" else (
            (56, 189, 248) if risk_level == "MEDIUM" else (16, 185, 129)
        )
    )

    # Top browser bar mockup
    draw.rectangle([(24, 24), (W - 24, 80)], fill=(15, 29, 58), outline=(33, 57, 107), width=2)
    draw.ellipse([(42, 43), (56, 57)], fill=(239, 68, 68))
    draw.ellipse([(64, 43), (78, 57)], fill=(245, 158, 11))
    draw.ellipse([(86, 43), (100, 57)], fill=(16, 185, 129))
    draw.rectangle([(120, 36), (W - 180, 68)], fill=(4, 8, 18), outline=(33, 57, 107), width=1)
    draw.text((134, 44), website_data["normalized_url"][:78], fill=(203, 213, 225), font=font_sm)

    # Badge
    draw.rectangle([(W - 160, 36), (W - 40, 68)], fill=accent)
    draw.text((W - 144, 44), f"{risk_level} {website_data['risk_score']:.0f}", fill=(255, 255, 255), font=font_sm)

    # Body panel
    draw.rectangle([(24, 96), (W - 24, H - 56)], fill=(11, 21, 43), outline=(33, 57, 107), width=2)
    mode_lbl = (
        "LIVE ISOLATED INSPECTION (NO JS / NO CREDENTIALS)"
        if website_data["analysis_mode"] == "live_safe"
        else (
            "BLOCKED BY SSRF GUARDRAIL"
            if website_data["analysis_mode"] == "blocked_ssrf"
            else "HEURISTIC SANDBOX PREVIEW (OFFLINE / SIMULATED)"
        )
    )
    draw.text((48, 120), "NETRATRACE  •  ISOLATED WEBSITE FORENSIC CAPTURE", fill=(56, 189, 248), font=font_md)
    draw.text((48, 148), mode_lbl, fill=(148, 163, 184), font=font_sm)
    draw.line([(48, 178), (W - 48, 178)], fill=(33, 57, 107), width=1)

    draw.text((48, 198), f"Domain: {website_data['domain']}", fill=(241, 245, 249), font=font_lg)
    draw.text((48, 240), f"Title: {website_data.get('page_title') or 'Unavailable / Not Fetched'}", fill=(203, 213, 225), font=font_md)
    draw.text(
        (48, 272),
        f"HTTPS: {'YES' if website_data['is_https'] else 'NO'}   |   SSL Valid: {'YES' if website_data['ssl_valid'] else 'NO'}   |   Login Form: {'DETECTED' if website_data['has_login_form'] else 'No'}   |   Payment Form: {'DETECTED' if website_data['has_payment_form'] else 'No'}",
        fill=(226, 232, 240),
        font=font_sm,
    )

    y = 314
    draw.text((48, y), "Key Findings:", fill=(56, 189, 248), font=font_md)
    y += 28
    reasons = website_data.get("risk_reasons") or []
    if reasons:
        for r in reasons[:4]:
            draw.text((62, y), f"• [{r.get('points', 0)} pts] {r.get('rule', '')}", fill=(248, 250, 252), font=font_sm)
            y += 24
    else:
        draw.text((62, y), "• No high-risk phishing indicators detected in preliminary scan.", fill=(16, 185, 129), font=font_sm)

    # Footer watermark
    draw.rectangle([(24, H - 46), (W - 24, H - 16)], fill=(15, 29, 58))
    draw.text(
        (40, H - 38),
        f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}  |  Preliminary visual summary — NOT live browser screenshot  |  TN Police Hackathon 2026",
        fill=(148, 163, 184),
        font=font_sm,
    )

    fname = f"web_{uuid.uuid4().hex[:10]}.png"
    out = settings.screenshots_dir / fname
    img.save(out, format="PNG")
    return str(out)


def analyze_website(
    db: Session,
    raw_url: str,
    user: User | None = None,
    force_live: bool = True,
    is_simulated_seed: bool = False,
) -> Website:
    url = normalize_url(raw_url)
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    domain = (parsed.hostname or "").lower()
    is_https = scheme == "https"

    # Pattern inspection
    url_low = url.lower()
    matched_patterns = [desc for kw, desc in SUSPICIOUS_PATTERNS if kw in url_low]
    tld_suspicious = any(domain.endswith(tld) for tld in HIGH_RISK_TLDS)
    has_ip_host = bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$", domain))
    if has_ip_host:
        matched_patterns.append("Raw IP address used instead of domain name")
    if domain.count("-") >= 2:
        matched_patterns.append("Excessive hyphens in domain (possible lookalike)")
    if len(domain.split(".")) >= 4:
        matched_patterns.append("Deep subdomain nesting")

    is_safe, ssrf_status, ips = validate_url_ssrf(url)

    ssl_valid = False
    ssl_issuer: str | None = None
    ssl_expires: str | None = None
    http_status: int | None = None
    redirect_chain: list[dict[str, Any]] = []
    page_title: str | None = None
    has_login = False
    has_payment = False
    content_flags: list[str] = []
    analysis_mode = "heuristic_simulated"
    is_simulated = True

    if not is_safe:
        analysis_mode = "blocked_ssrf"
        is_simulated = False
        content_flags.append(ssrf_status)
        summary = f"Scan blocked by SSRF security controls: {ssrf_status}"
        risk_res = {
            "risk_score": 0.0,
            "risk_level": "LOW",
            "risk_reasons": [{"rule": "SSRF Protection Block", "points": 0.0, "detail": ssrf_status}],
        }
    else:
        attempted_live = False
        if force_live and settings.WEBSITE_LIVE_FETCH_ENABLED and not is_simulated_seed and ssrf_status == "ok":
            attempted_live = True
            try:
                if is_https:
                    ssl_valid, ssl_issuer, ssl_expires = _inspect_ssl(domain, parsed.port or 443)
                # Manual redirect loop with per-hop SSRF validation
                current = url
                with httpx.Client(
                    timeout=settings.WEBSITE_FETCH_TIMEOUT_SECONDS,
                    follow_redirects=False,
                    headers={"User-Agent": "NETRATRACE-SafeInspector/1.0 (+TN-Police-Hackathon)"},
                    verify=True,
                ) as client:
                    for hop in range(settings.WEBSITE_MAX_REDIRECTS + 1):
                        ok, hop_reason, _ = validate_url_ssrf(current)
                        if not ok:
                            content_flags.append(f"Unsafe redirect blocked: {hop_reason}")
                            redirect_chain.append({"url": current, "status": "blocked_ssrf", "note": hop_reason})
                            break
                        with client.stream("GET", current) as resp:
                            http_status = resp.status_code
                            redirect_chain.append({"url": current, "status": resp.status_code})
                            if resp.status_code in (301, 302, 303, 307, 308):
                                loc = resp.headers.get("location")
                                if not loc:
                                    break
                                current = urljoin(current, loc)
                                continue
                            # Read bounded bytes safely (never execute JS or download binaries)
                            ctype = resp.headers.get("content-type", "")
                            if "text/html" in ctype.lower() or "text/plain" in ctype.lower():
                                chunks = []
                                total = 0
                                for ch in resp.iter_bytes(8192):
                                    chunks.append(ch)
                                    total += len(ch)
                                    if total >= settings.WEBSITE_MAX_RESPONSE_BYTES:
                                        break
                                html = b"".join(chunks).decode("utf-8", errors="replace")
                                parsed_html = _analyze_html(html)
                                page_title = parsed_html["page_title"]
                                has_login = parsed_html["has_login_form"]
                                has_payment = parsed_html["has_payment_form"]
                                content_flags.extend(parsed_html["content_flags"])
                            else:
                                content_flags.append(f"Non-HTML response blocked from inspection ({ctype[:60]})")
                            analysis_mode = "live_safe"
                            is_simulated = False
                            break
            except Exception as exc:
                content_flags.append(f"Live fetch unavailable ({type(exc).__name__}); heuristic offline analysis applied.")

        # Heuristic offline simulation when live fetch is unavailable or seeded demo
        if analysis_mode != "live_safe":
            is_simulated = True
            if any(k in url_low for k in ("kyc", "login", "verify", "eb-bill", "sbi", "hdfc", "parivahan", "challan")):
                has_login = True
                content_flags.append("[Simulated Heuristic] URL path suggests credential/OTP collection form.")
            if any(k in url_low for k in ("pay", "upi", "bill", "refund", "loan", "customs", "invest", "task", "crypto")):
                has_payment = True
                content_flags.append("[Simulated Heuristic] URL pattern indicates payment/UPI solicitation.")
            if tld_suspicious or not is_https:
                ssl_valid = False
                ssl_issuer = "Unverified / Missing (simulated offline)"
            else:
                ssl_valid = True
                ssl_issuer = "DV TLS (simulated offline check)"
            page_title = page_title or f"Simulated Inspection — {domain}"
            if attempted_live:
                analysis_mode = "heuristic_simulated"
            if len(matched_patterns) >= 2:
                redirect_chain = redirect_chain or [
                    {"url": url, "status": 302},
                    {"url": f"{scheme}://{domain}/verify-session", "status": 200},
                ]

        cfg = get_risk_config(db)
        risk_res = score_website(
            is_https=is_https,
            ssl_valid=ssl_valid,
            suspicious_patterns=matched_patterns,
            has_login_form=has_login,
            has_payment_form=has_payment,
            redirect_count=len(redirect_chain),
            tld_suspicious=tld_suspicious,
            config=cfg,
        )
        mode_note = "Live isolated HTTP inspection" if analysis_mode == "live_safe" else "Offline heuristic/simulated analysis"
        summary = (
            f"{mode_note} of {domain} classified as {risk_res['risk_level']} "
            f"(risk score {risk_res['risk_score']}/100). "
            f"Detected {len(matched_patterns)} suspicious pattern(s), "
            f"login form: {'yes' if has_login else 'no'}, payment cues: {'yes' if has_payment else 'no'}."
        )

    domain_info = {
        "hostname": domain,
        "tld": f".{domain.rsplit('.', 1)[-1]}" if "." in domain else "unknown",
        "tld_high_risk": tld_suspicious,
        "uses_ip_literal": has_ip_host,
        "hyphen_count": domain.count("-"),
        "subdomain_depth": max(0, len(domain.split(".")) - 2),
        "ssrf_check": ssrf_status,
        "resolved_ip_count": len(ips),
    }

    preview_payload = {
        "normalized_url": url,
        "domain": domain,
        "page_title": page_title,
        "is_https": is_https,
        "ssl_valid": ssl_valid,
        "has_login_form": has_login,
        "has_payment_form": has_payment,
        "risk_score": risk_res["risk_score"],
        "risk_level": risk_res["risk_level"],
        "risk_reasons": risk_res["risk_reasons"],
        "analysis_mode": analysis_mode,
    }
    screenshot_path = _generate_preview_image(preview_payload)

    site = Website(
        url=raw_url.strip()[:1024],
        normalized_url=url[:1024],
        domain=domain[:255],
        scheme=scheme[:12],
        ip_addresses=ips[:10],
        is_https=is_https,
        ssl_valid=ssl_valid,
        ssl_issuer=ssl_issuer,
        ssl_expires_at=ssl_expires,
        http_status=http_status,
        redirect_chain=redirect_chain,
        page_title=page_title,
        suspicious_patterns=matched_patterns,
        has_login_form=has_login,
        has_payment_form=has_payment,
        content_flags=content_flags,
        domain_info=domain_info,
        risk_score=risk_res["risk_score"],
        risk_level=risk_res["risk_level"],
        risk_reasons=risk_res["risk_reasons"],
        analysis_mode=analysis_mode,
        summary=summary,
        screenshot_path=screenshot_path,
        is_simulated=is_simulated,
        last_checked_at=datetime.now(timezone.utc),
        submitted_by_id=user.id if user else None,
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return site
