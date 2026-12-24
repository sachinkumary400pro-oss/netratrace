import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.config import settings
from app.core.security import get_current_user
from app.db.models import Complaint, Indicator, User
from app.db.schemas import ComplaintCreate, ComplaintOut, IndicatorOut
from app.db.session import get_db
from app.services.agents import run_complaint_analysis
from app.services.evidence_service import store_evidence
from app.services.file_parser import parse_uploaded_complaints
from app.services.graph_service import find_related_complaints

router = APIRouter(prefix="/api/complaints", tags=["Complaint Intelligence"])


def _serialize_complaint(db: Session, c: Complaint, include_indicators: bool = True) -> dict:
    inds = db.query(Indicator).filter(Indicator.complaint_id == c.id).all() if include_indicators else []
    count = len(inds) if include_indicators else db.query(Indicator).filter(Indicator.complaint_id == c.id).count()
    data = ComplaintOut.model_validate(c).model_dump()
    data["indicator_count"] = count
    data["indicators"] = [IndicatorOut.model_validate(i).model_dump() for i in inds]
    return data


def _next_case_number(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    suffix = uuid.uuid4().hex[:5].upper()
    return f"TNP-CC-{year}-{suffix}"


@router.get("")
def list_complaints(
    search: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    q = db.query(Complaint)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(or_(
            Complaint.case_number.ilike(like),
            Complaint.title.ilike(like),
            Complaint.description.ilike(like),
            Complaint.complainant_name.ilike(like),
        ))
    if risk_level and risk_level != "ALL":
        q = q.filter(Complaint.risk_level == risk_level.upper())
    if status and status != "ALL":
        q = q.filter(Complaint.status == status.lower())
    if district and district != "ALL":
        q = q.filter(Complaint.district == district)
    if category and category != "ALL":
        q = q.filter(Complaint.category == category)

    items = q.order_by(Complaint.created_at.desc()).all()
    return [_serialize_complaint(db, c, include_indicators=False) for c in items]


@router.post("")
def create_complaint(
    payload: ComplaintCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = Complaint(
        case_number=_next_case_number(db),
        title=payload.title.strip(),
        description=payload.description.strip(),
        complainant_name=(payload.complainant_name or "Anonymous Citizen").strip(),
        district=payload.district.strip(),
        category=payload.category.strip(),
        source=payload.source,
        loss_amount_inr=payload.loss_amount_inr,
        status="new",
        is_simulated=False,
        assigned_to_id=current_user.id,
    )
    db.add(c)
    db.commit()
    db.refresh(c)

    if payload.auto_analyze:
        run_complaint_analysis(db, c, is_simulated=False)

    log_audit(
        db,
        action="COMPLAINT_CREATED",
        resource_type="complaint",
        resource_id=c.case_number,
        user=current_user,
        details={"source": c.source, "auto_analyze": payload.auto_analyze},
        ip_address=request.client.host if request.client else None,
    )
    return _serialize_complaint(db, c, include_indicators=True)


@router.post("/upload")
async def upload_complaints(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    allowed_ext = {"csv", "xlsx", "xlsm", "pdf", "txt", "log", "md"}
    ext = file.filename.lower().rsplit(".", 1)[-1] if "." in file.filename else ""
    if ext not in allowed_ext:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '.{ext}'. Allowed: CSV, XLSX, PDF, TXT.")

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")

    try:
        rows = parse_uploaded_complaints(file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse uploaded file: {exc}")

    if not rows:
        raise HTTPException(status_code=400, detail="No valid complaint entries found in uploaded file.")

    created = []
    for row in rows:
        c = Complaint(
            case_number=_next_case_number(db),
            title=row["title"],
            description=row["description"],
            complainant_name=row["complainant_name"],
            district=row["district"],
            category=row["category"],
            source=row["source"],
            loss_amount_inr=row["loss_amount_inr"],
            status="new",
            is_simulated=False,
            assigned_to_id=current_user.id,
        )
        db.add(c)
        db.commit()
        db.refresh(c)
        run_complaint_analysis(db, c, is_simulated=False)
        created.append(_serialize_complaint(db, c, include_indicators=True))

    # Vault original uploaded file with SHA-256 for chain of custody
    store_evidence(
        db,
        title=f"Complaint Upload: {file.filename}",
        file_name=file.filename,
        data=content,
        evidence_type="complaint_file",
        description=f"Uploaded via Complaint Intelligence module ({len(created)} complaint(s) parsed).",
        complaint_id=created[0]["id"] if created else None,
        user=current_user,
        is_simulated=False,
    )

    log_audit(
        db,
        action="COMPLAINTS_UPLOADED",
        resource_type="complaint",
        resource_id=file.filename,
        user=current_user,
        details={"count": len(created), "file_size": len(content)},
        ip_address=request.client.host if request.client else None,
    )
    return {"uploaded_count": len(created), "complaints": created}


@router.get("/{complaint_id}")
def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    data = _serialize_complaint(db, c, include_indicators=True)
    data["related_complaints"] = find_related_complaints(db, c.id)
    return data


@router.post("/{complaint_id}/analyze")
def analyze_complaint_endpoint(
    complaint_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    res = run_complaint_analysis(db, c, is_simulated=c.is_simulated)
    log_audit(
        db,
        action="COMPLAINT_ANALYZED",
        resource_type="complaint",
        resource_id=c.case_number,
        user=current_user,
        details={"risk_score": c.risk_score, "indicator_count": len(res["indicators"])},
        ip_address=request.client.host if request.client else None,
    )
    data = _serialize_complaint(db, c, include_indicators=True)
    data["related_complaints"] = res["related_complaints"]
    return data


@router.delete("/{complaint_id}")
def delete_complaint(
    complaint_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found")
    case_num = c.case_number
    db.delete(c)
    db.commit()
    log_audit(
        db,
        action="COMPLAINT_DELETED",
        resource_type="complaint",
        resource_id=case_num,
        user=current_user,
        ip_address=request.client.host if request.client else None,
    )
    return {"deleted": True, "case_number": case_num}
