from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.security import get_current_user
from app.db.models import Complaint, Investigation, User
from app.db.schemas import InvestigationOut, InvestigationRunRequest
from app.db.session import get_db
from app.services.agents import run_multi_agent_investigation
from app.services.extractor import nlp_engine_status
from app.services.ollama_client import check_ollama_health

router = APIRouter(prefix="/api/investigations", tags=["Agentic AI Investigation"])


def _serialize(inv: Investigation, comp: Complaint | None) -> dict:
    d = InvestigationOut.model_validate(inv).model_dump()
    d["case_number"] = comp.case_number if comp else None
    d["complaint_title"] = comp.title if comp else None
    return d


@router.get("/engine-status")
def engine_status(_user: User = Depends(get_current_user)):
    return {
        "ollama": check_ollama_health(),
        "nlp": nlp_engine_status(),
        "agents": [
            {"step": 1, "name": "Complaint Analysis Agent", "role": "NLP Triage & Category Classification"},
            {"step": 2, "name": "Digital Indicator Extraction Agent", "role": "Phone / UPI / URL / Email / Handle Extraction"},
            {"step": 3, "name": "Website Intelligence Agent", "role": "SSRF-Safe Phishing & SSL Inspection"},
            {"step": 4, "name": "Fraud Risk Assessment Agent", "role": "Explainable Rule-Based Scoring"},
            {"step": 5, "name": "Intelligence Correlation Agent", "role": "Cross-Case Graph Linkage"},
            {"step": 6, "name": "Investigation Report Generation Agent", "role": "Local LLM / Fallback Brief Synthesis"},
        ],
    }


@router.get("")
def list_investigations(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    invs = db.query(Investigation).order_by(Investigation.started_at.desc()).all()
    comps = {c.id: c for c in db.query(Complaint).all()}
    return [_serialize(i, comps.get(i.complaint_id)) for i in invs]


@router.get("/{investigation_id}")
def get_investigation(
    investigation_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    comp = db.query(Complaint).filter(Complaint.id == inv.complaint_id).first()
    return _serialize(inv, comp)


@router.post("/run")
def run_investigation(
    payload: InvestigationRunRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comp = db.query(Complaint).filter(Complaint.id == payload.complaint_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Complaint not found")

    inv = run_multi_agent_investigation(db, comp, user=current_user, use_ollama=payload.use_ollama)
    log_audit(
        db,
        action="AI_INVESTIGATION_RUN",
        resource_type="investigation",
        resource_id=inv.investigation_code,
        user=current_user,
        details={"case_number": comp.case_number, "llm_provider": inv.llm_provider, "risk_level": inv.risk_level},
        ip_address=request.client.host if request.client else None,
    )
    return _serialize(inv, comp)
