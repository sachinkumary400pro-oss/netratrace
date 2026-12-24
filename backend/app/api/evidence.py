from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.config import settings
from app.core.security import get_current_user
from app.db.models import Complaint, Evidence, User
from app.db.schemas import EvidenceOut
from app.db.session import get_db
from app.services.evidence_service import append_custody_event, store_evidence, verify_evidence_integrity

router = APIRouter(prefix="/api/evidence", tags=["Digital Evidence Management"])


@router.get("", response_model=list[EvidenceOut])
def list_evidence(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return db.query(Evidence).order_by(Evidence.created_at.desc()).all()


@router.post("/upload", response_model=EvidenceOut)
async def upload_evidence(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(...),
    evidence_type: str = Form("document"),
    description: str = Form(""),
    complaint_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    blocked_ext = {"exe", "bat", "cmd", "msi", "ps1", "vbs", "scr", "com", "dll"}
    ext = file.filename.lower().rsplit(".", 1)[-1] if "." in file.filename else ""
    if ext in blocked_ext:
        raise HTTPException(status_code=400, detail=f"Executable file type '.{ext}' is blocked for safety.")

    data = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(data) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.")

    if complaint_id is not None:
        comp = db.query(Complaint).filter(Complaint.id == complaint_id).first()
        if not comp:
            raise HTTPException(status_code=404, detail="Referenced complaint not found")

    ev = store_evidence(
        db,
        title=title.strip(),
        file_name=file.filename,
        data=data,
        evidence_type=evidence_type,
        description=description.strip(),
        complaint_id=complaint_id,
        user=current_user,
        is_simulated=False,
    )
    log_audit(
        db,
        action="EVIDENCE_UPLOADED",
        resource_type="evidence",
        resource_id=ev.evidence_code,
        user=current_user,
        details={"file_name": ev.file_name, "sha256": ev.sha256_hash, "size": ev.file_size},
        ip_address=request.client.host if request.client else None,
    )
    return ev


@router.post("/{evidence_id}/verify")
def verify_evidence(
    evidence_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ev = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence item not found")
    res = verify_evidence_integrity(db, ev, user=current_user)
    log_audit(
        db,
        action="EVIDENCE_VERIFIED",
        resource_type="evidence",
        resource_id=ev.evidence_code,
        user=current_user,
        details=res,
        ip_address=request.client.host if request.client else None,
    )
    return res


@router.get("/{evidence_id}/download")
def download_evidence(
    evidence_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ev = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Evidence item not found")
    p = Path(ev.stored_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Evidence file missing from storage")
    append_custody_event(db, ev, "DOWNLOADED", current_user.username, f"Evidence downloaded by {current_user.full_name}.")
    log_audit(
        db,
        action="EVIDENCE_DOWNLOADED",
        resource_type="evidence",
        resource_id=ev.evidence_code,
        user=current_user,
        ip_address=request.client.host if request.client else None,
    )
    return FileResponse(p, media_type=ev.mime_type, filename=ev.file_name)
