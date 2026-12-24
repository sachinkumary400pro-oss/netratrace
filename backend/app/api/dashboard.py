from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.models import Alert, Complaint, Evidence, Indicator, Investigation, Report, User, Website
from app.db.schemas import AlertOut
from app.db.session import get_db
from app.services.patrol_service import detect_duplicate_indicators

router = APIRouter(prefix="/api/dashboard", tags=["Command Dashboard"])


@router.get("/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    complaints = db.query(Complaint).all()
    indicators = db.query(Indicator).all()
    websites = db.query(Website).all()
    investigations = db.query(Investigation).order_by(Investigation.started_at.desc()).limit(6).all()
    alerts = db.query(Alert).order_by(Alert.created_at.desc()).limit(10).all()

    total_complaints = len(complaints)
    analyzed_complaints = sum(1 for c in complaints if c.status in ("analyzed", "investigating", "closed"))
    suspicious_websites = sum(1 for w in websites if w.risk_level in ("MEDIUM", "HIGH", "CRITICAL"))
    high_risk_websites = sum(1 for w in websites if w.risk_level in ("HIGH", "CRITICAL"))

    phone_count = len({i.normalized_value for i in indicators if i.indicator_type == "phone"})
    upi_count = len({i.normalized_value for i in indicators if i.indicator_type == "upi"})
    url_count = len({i.normalized_value for i in indicators if i.indicator_type == "url"})
    email_count = len({i.normalized_value for i in indicators if i.indicator_type == "email"})
    domain_count = len({i.normalized_value for i in indicators if i.indicator_type == "domain"})
    handle_count = len({i.normalized_value for i in indicators if i.indicator_type == "social_handle"})

    duplicates = detect_duplicate_indicators(db, min_count=2)
    risk_counts = Counter(c.risk_level for c in complaints)
    category_counts = Counter(c.category for c in complaints)
    district_counts = Counter(c.district for c in complaints)
    total_loss = sum(float(c.loss_amount_inr or 0) for c in complaints)

    # Trend chart over last 14 days
    now = datetime.now(timezone.utc).date()
    day_map: dict[str, dict[str, float]] = {}
    for offset in range(13, -1, -1):
        d = (now - timedelta(days=offset)).isoformat()
        day_map[d] = {"date": d[5:], "complaints": 0, "high_risk": 0, "loss_k": 0.0}
    for c in complaints:
        dt = c.reported_at.date().isoformat() if c.reported_at else now.isoformat()
        if dt in day_map:
            day_map[dt]["complaints"] += 1
            if c.risk_level in ("HIGH", "CRITICAL"):
                day_map[dt]["high_risk"] += 1
            day_map[dt]["loss_k"] = round(day_map[dt]["loss_k"] + (c.loss_amount_inr or 0) / 1000.0, 1)

    complaint_lookup = {c.id: c for c in complaints}
    recent_invs = [
        {
            "id": inv.id,
            "investigation_code": inv.investigation_code,
            "complaint_id": inv.complaint_id,
            "case_number": complaint_lookup[inv.complaint_id].case_number if inv.complaint_id in complaint_lookup else "",
            "title": complaint_lookup[inv.complaint_id].title if inv.complaint_id in complaint_lookup else "",
            "risk_level": inv.risk_level,
            "risk_score": inv.risk_score,
            "status": inv.status,
            "llm_provider": inv.llm_provider,
            "is_simulated": inv.is_simulated,
            "started_at": inv.started_at.isoformat(),
        }
        for inv in investigations
    ]

    return {
        "kpis": {
            "total_complaints": total_complaints,
            "analyzed_complaints": analyzed_complaints,
            "suspicious_websites": suspicious_websites,
            "high_risk_websites": high_risk_websites,
            "extracted_phones": phone_count,
            "extracted_upis": upi_count,
            "extracted_urls": url_count,
            "connected_indicators": len(duplicates),
            "total_evidence": db.query(Evidence).count(),
            "total_reports": db.query(Report).count(),
            "unread_alerts": db.query(Alert).filter(Alert.is_read == False).count(),  # noqa: E712
            "total_loss_inr": round(total_loss, 2),
        },
        "risk_distribution": [
            {"name": lvl, "value": int(risk_counts.get(lvl, 0))}
            for lvl in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        ],
        "indicator_distribution": [
            {"name": "Phones", "value": phone_count},
            {"name": "UPI IDs", "value": upi_count},
            {"name": "URLs", "value": url_count},
            {"name": "Domains", "value": domain_count},
            {"name": "Emails", "value": email_count},
            {"name": "Handles", "value": handle_count},
        ],
        "category_distribution": [
            {"name": k, "value": int(v)}
            for k, v in category_counts.most_common(8)
        ],
        "district_distribution": [
            {"name": k, "value": int(v)}
            for k, v in district_counts.most_common(8)
        ],
        "activity_trend": list(day_map.values()),
        "recent_investigations": recent_invs,
        "critical_alerts": [AlertOut.model_validate(a).model_dump() for a in alerts],
        "has_simulated_data": any(c.is_simulated for c in complaints),
    }


@router.patch("/alerts/{alert_id}/read")
def mark_alert_read(
    alert_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if alert:
        alert.is_read = True
        db.commit()
    return {"ok": True}
