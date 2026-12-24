from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.security import get_current_user
from app.db.models import Complaint, Report, User
from app.db.schemas import ReportCreateRequest, ReportOut
from app.db.session import get_db
from app.services.report_service import generate_report

router = APIRouter(prefix="/api/reports", tags=["Investigation Reports"])


def _serialize(r: Report) -> dict:
    return ReportOut(
        id=r.id,
        report_code=r.report_code,
        title=r.title,
        report_type=r.report_type,
        complaint_id=r.complaint_id,
        investigation_id=r.investigation_id,
        risk_level=r.risk_level,
        risk_score=r.risk_score,
        analyst_observations=r.analyst_observations,
        has_pdf=bool(r.pdf_path and Path(r.pdf_path).exists()),
        has_csv=bool(r.csv_path and Path(r.csv_path).exists()),
        has_xlsx=bool(r.xlsx_path and Path(r.xlsx_path).exists()),
        payload_snapshot=r.payload_snapshot or {},
        is_simulated=r.is_simulated,
        created_at=r.created_at,
    ).model_dump()


@router.get("")
def list_reports(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    reports = db.query(Report).order_by(Report.created_at.desc()).all()
    return [_serialize(r) for r in reports]


@router.post("/generate")
def create_report(
    payload: ReportCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comp = db.query(Complaint).filter(Complaint.id == payload.complaint_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Complaint not found")
    rep = generate_report(
        db,
        comp,
        report_type=payload.report_type,
        analyst_observations=payload.analyst_observations or "",
        user=current_user,
    )
    log_audit(
        db,
        action="REPORT_GENERATED",
        resource_type="report",
        resource_id=rep.report_code,
        user=current_user,
        details={"case_number": comp.case_number, "report_type": rep.report_type},
        ip_address=request.client.host if request.client else None,
    )
    return _serialize(rep)


@router.get("/{report_id}/download/{fmt}")
def download_report(
    report_id: int,
    fmt: str,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    rep = db.query(Report).filter(Report.id == report_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found")
    if fmt == "pdf":
        p, mime, ext = Path(rep.pdf_path or ""), "application/pdf", "pdf"
    elif fmt == "csv":
        p, mime, ext = Path(rep.csv_path or ""), "text/csv", "csv"
    elif fmt == "xlsx":
        p, mime, ext = Path(rep.xlsx_path or ""), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"
    else:
        raise HTTPException(status_code=400, detail="Format must be pdf, csv, or xlsx")

    if not p.exists():
        raise HTTPException(status_code=404, detail=f"{fmt.upper()} file not found")
    return FileResponse(p, media_type=mime, filename=f"{rep.report_code}.{ext}")
