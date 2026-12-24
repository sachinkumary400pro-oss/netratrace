from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.security import get_current_user, require_admin
from app.db.models import Complaint, SystemSetting, User
from app.db.schemas import RiskConfigUpdate
from app.db.session import get_db
from app.services.agents import run_complaint_analysis
from app.services.extractor import extract_indicators
from app.services.risk_engine import RISK_CONFIG_KEY, get_risk_config, score_complaint

router = APIRouter(prefix="/api/risk", tags=["Fraud Risk Assessment"])


class EvaluatePayload(BaseModel):
    description: str
    loss_amount_inr: float = 0.0
    shared_indicator_count: int = 0


@router.get("/config")
def read_risk_config(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    cfg = get_risk_config(db)
    return {
        **cfg,
        "disclaimer": "Risk scores are preliminary investigative assessments, not proof of criminal activity.",
    }


@router.put("/config")
def update_risk_config(
    payload: RiskConfigUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    setting = db.query(SystemSetting).filter(SystemSetting.key == RISK_CONFIG_KEY).first()
    new_val = {"weights": payload.weights, "thresholds": payload.thresholds}
    if setting:
        setting.value = new_val
    else:
        setting = SystemSetting(key=RISK_CONFIG_KEY, value=new_val, description="Explainable risk engine config")
        db.add(setting)
    db.commit()

    # Re-score all complaints with updated configurable weights
    complaints = db.query(Complaint).all()
    for c in complaints:
        run_complaint_analysis(db, c, is_simulated=c.is_simulated)

    log_audit(
        db,
        action="RISK_CONFIG_UPDATED",
        resource_type="system_setting",
        resource_id=RISK_CONFIG_KEY,
        user=admin,
        details={"rescore_count": len(complaints)},
        ip_address=request.client.host if request.client else None,
    )
    return {"updated": True, "rescore_count": len(complaints), "config": new_val}


@router.post("/evaluate")
def evaluate_risk(
    payload: EvaluatePayload,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    cfg = get_risk_config(db)
    inds = extract_indicators(payload.description)
    res = score_complaint(
        description=payload.description,
        indicators=inds,
        loss_amount_inr=payload.loss_amount_inr,
        shared_indicator_count=payload.shared_indicator_count,
        config=cfg,
    )
    return {**res, "extracted_indicators": inds}


@router.get("/overview")
def risk_overview(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    complaints = db.query(Complaint).order_by(Complaint.risk_score.desc()).all()
    return [
        {
            "id": c.id,
            "case_number": c.case_number,
            "title": c.title,
            "district": c.district,
            "category": c.category,
            "risk_score": c.risk_score,
            "risk_level": c.risk_level,
            "confidence": c.confidence,
            "risk_reasons": c.risk_reasons,
            "loss_amount_inr": c.loss_amount_inr,
            "is_simulated": c.is_simulated,
        }
        for c in complaints
    ]
