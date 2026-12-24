"""Automated Cyber Patrolling service for authorised public intelligence sources,
submitted suspicious URLs, duplicate indicator detection, and alert generation."""

from __future__ import annotations

import uuid
from collections import Counter
from datetime import datetime, timezone
from typing import Any
from sqlalchemy.orm import Session

from app.db.models import Alert, Indicator, PatrolRun, PatrolSource, User
from app.services.website_analyzer import analyze_website

# Fictional/simulated hackathon public intelligence feed entries
SIMULATED_PATROL_URLS = [
    "http://tangedco-eb-pay-urgent.xyz/bill-update",
    "https://sbi-kyc-verify-portal.top/login",
    "https://tn-echallan-parivahan-pay.online/fine",
    "https://vip-stock-profit-club.vip/register",
    "http://fedex-customs-clearance-fee.click/parcel",
    "https://hdfc-reward-points-claim.site/otp",
]


def detect_duplicate_indicators(db: Session, min_count: int = 2) -> list[dict[str, Any]]:
    inds = db.query(Indicator).all()
    counts = Counter((i.indicator_type, i.normalized_value) for i in inds)
    results = []
    for (itype, norm), cnt in counts.most_common(40):
        if cnt < min_count:
            continue
        matching = [i for i in inds if i.indicator_type == itype and i.normalized_value == norm]
        complaint_ids = sorted({i.complaint_id for i in matching})
        if len(complaint_ids) < min_count:
            continue
        results.append({
            "indicator_type": itype,
            "value": matching[0].value,
            "normalized_value": norm,
            "occurrence_count": len(complaint_ids),
            "complaint_ids": complaint_ids,
            "is_suspicious": any(i.is_suspicious for i in matching),
            "note": "Shared across multiple complaints — requires investigator verification.",
        })
    return results


def execute_patrol_run(
    db: Session,
    source: PatrolSource | None = None,
    submitted_urls: list[str] | None = None,
    user: User | None = None,
) -> PatrolRun:
    now = datetime.now(timezone.utc)
    run_code = f"PTR-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    urls_to_check = [u.strip() for u in (submitted_urls or []) if u.strip()]

    is_sim = False
    if not urls_to_check:
        # Use clearly labeled simulated hackathon intelligence feed
        urls_to_check = SIMULATED_PATROL_URLS[:3]
        is_sim = True

    findings: list[dict[str, Any]] = []
    alerts_created = 0

    for u in urls_to_check[:10]:
        site = analyze_website(
            db,
            u,
            user=user,
            force_live=not is_sim,
            is_simulated_seed=is_sim,
        )
        findings.append({
            "url": site.normalized_url,
            "domain": site.domain,
            "website_id": site.id,
            "risk_score": site.risk_score,
            "risk_level": site.risk_level,
            "analysis_mode": site.analysis_mode,
            "is_simulated": site.is_simulated,
        })
        if site.risk_level in ("HIGH", "CRITICAL"):
            db.add(Alert(
                alert_code=f"ALT-{uuid.uuid4().hex[:8].upper()}",
                title=f"Patrol Detection: {site.domain} ({site.risk_level})",
                message=(
                    f"Cyber patrolling detected suspicious URL {site.normalized_url} "
                    f"with score {site.risk_score}/100 ({site.analysis_mode})."
                ),
                severity=site.risk_level,
                source_type="patrol",
                reference_id=site.domain,
                is_simulated=site.is_simulated,
            ))
            alerts_created += 1

    duplicates = detect_duplicate_indicators(db, min_count=2)
    if duplicates:
        top_dup = duplicates[0]
        exists = db.query(Alert).filter(
            Alert.source_type == "correlation",
            Alert.reference_id == top_dup["normalized_value"][:80],
        ).first()
        if not exists:
            db.add(Alert(
                alert_code=f"ALT-{uuid.uuid4().hex[:8].upper()}",
                title=f"Duplicate {top_dup['indicator_type'].upper()} Across {top_dup['occurrence_count']} Cases",
                message=(
                    f"Indicator '{top_dup['value']}' appears in {top_dup['occurrence_count']} complaints. "
                    f"Review in Intelligence Network Graph."
                ),
                severity="HIGH",
                source_type="correlation",
                reference_id=top_dup["normalized_value"][:80],
                is_simulated=is_sim,
            ))
            alerts_created += 1

    run = PatrolRun(
        run_code=run_code,
        source_id=source.id if source else None,
        source_name=source.name if source else ("Submitted URL Inspection" if not is_sim else "Simulated TN Cyber Watchlist"),
        status="completed",
        urls_analyzed=len(findings),
        duplicates_detected=len(duplicates),
        alerts_created=alerts_created,
        findings=findings,
        is_simulated=is_sim,
        started_at=now,
        completed_at=datetime.now(timezone.utc),
    )
    db.add(run)

    if source:
        source.last_run_at = datetime.now(timezone.utc)
        source.items_checked = (source.items_checked or 0) + len(findings)
        source.alerts_generated = (source.alerts_generated or 0) + alerts_created

    db.commit()
    db.refresh(run)
    return run
