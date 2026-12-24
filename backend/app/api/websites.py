from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.security import get_current_user
from app.db.models import User, Website
from app.db.schemas import WebsiteAnalyzeRequest, WebsiteOut
from app.db.session import get_db
from app.services.website_analyzer import analyze_website

router = APIRouter(prefix="/api/websites", tags=["Fraud Website Detection"])


@router.get("", response_model=list[WebsiteOut])
def list_websites(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return db.query(Website).order_by(Website.last_checked_at.desc()).all()


@router.post("/analyze", response_model=WebsiteOut)
def analyze_url(
    payload: WebsiteAnalyzeRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.url.strip():
        raise HTTPException(status_code=400, detail="URL is required")
    site = analyze_website(db, payload.url.strip(), user=current_user, force_live=payload.force_live)
    log_audit(
        db,
        action="WEBSITE_ANALYZED",
        resource_type="website",
        resource_id=str(site.id),
        user=current_user,
        details={"url": site.normalized_url, "mode": site.analysis_mode, "risk_level": site.risk_level},
        ip_address=request.client.host if request.client else None,
    )
    return site


@router.get("/{website_id}", response_model=WebsiteOut)
def get_website(
    website_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    site = db.query(Website).filter(Website.id == website_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Website record not found")
    return site


@router.get("/{website_id}/screenshot")
def get_website_screenshot(
    website_id: int,
    db: Session = Depends(get_db),
):
    site = db.query(Website).filter(Website.id == website_id).first()
    if not site or not site.screenshot_path:
        raise HTTPException(status_code=404, detail="Screenshot preview not available")
    p = Path(site.screenshot_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Screenshot file missing")
    return FileResponse(p, media_type="image/png", filename=f"{site.domain}_preview.png")
