from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.security import get_current_user
from app.db.models import Alert, PatrolRun, PatrolSource, User
from app.db.schemas import AlertOut, PatrolRunRequest, PatrolSourceCreate
from app.db.session import get_db
from app.services.patrol_service import detect_duplicate_indicators, execute_patrol_run

router = APIRouter(prefix="/api/patrol", tags=["Automated Cyber Patrolling"])


@router.get("/overview")
def get_patrol_overview(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    sources = db.query(PatrolSource).order_by(PatrolSource.created_at.desc()).all()
    runs = db.query(PatrolRun).order_by(PatrolRun.started_at.desc()).limit(25).all()
    duplicates = detect_duplicate_indicators(db, min_count=2)
    alerts = db.query(Alert).order_by(Alert.created_at.desc()).limit(30).all()

    return {
        "sources": [
            {
                "id": s.id,
                "name": s.name,
                "source_type": s.source_type,
                "source_url": s.source_url,
                "description": s.description,
                "schedule_interval_minutes": s.schedule_interval_minutes,
                "is_active": s.is_active,
                "last_run_at": s.last_run_at.isoformat() if s.last_run_at else None,
                "items_checked": s.items_checked,
                "alerts_generated": s.alerts_generated,
                "is_simulated": s.is_simulated,
            }
            for s in sources
        ],
        "runs": [
            {
                "id": r.id,
                "run_code": r.run_code,
                "source_id": r.source_id,
                "source_name": r.source_name,
                "status": r.status,
                "urls_analyzed": r.urls_analyzed,
                "duplicates_detected": r.duplicates_detected,
                "alerts_created": r.alerts_created,
                "findings": r.findings,
                "is_simulated": r.is_simulated,
                "started_at": r.started_at.isoformat(),
                "completed_at": r.completed_at.isoformat(),
            }
            for r in runs
        ],
        "duplicates": duplicates,
        "alerts": [AlertOut.model_validate(a).model_dump() for a in alerts],
    }


@router.post("/sources")
def create_source(
    payload: PatrolSourceCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if db.query(PatrolSource).filter(PatrolSource.name == payload.name.strip()).first():
        raise HTTPException(status_code=400, detail="Source with this name already exists")
    src = PatrolSource(
        name=payload.name.strip(),
        source_type=payload.source_type,
        source_url=payload.source_url,
        description=payload.description,
        schedule_interval_minutes=payload.schedule_interval_minutes,
        is_active=payload.is_active,
        is_simulated=False,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    log_audit(
        db,
        action="PATROL_SOURCE_CREATED",
        resource_type="patrol_source",
        resource_id=str(src.id),
        user=current_user,
        ip_address=request.client.host if request.client else None,
    )
    return {"id": src.id, "name": src.name, "is_active": src.is_active}


@router.patch("/sources/{source_id}/toggle")
def toggle_source(
    source_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    src = db.query(PatrolSource).filter(PatrolSource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Patrol source not found")
    src.is_active = not src.is_active
    db.commit()
    log_audit(db, action="PATROL_SOURCE_TOGGLED", resource_type="patrol_source", resource_id=str(src.id), user=current_user, details={"is_active": src.is_active})
    return {"id": src.id, "is_active": src.is_active}


@router.post("/run")
def run_patrol(
    payload: PatrolRunRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    src = None
    if payload.source_id:
        src = db.query(PatrolSource).filter(PatrolSource.id == payload.source_id).first()
        if not src:
            raise HTTPException(status_code=404, detail="Patrol source not found")

    run = execute_patrol_run(db, source=src, submitted_urls=payload.urls, user=current_user)
    log_audit(
        db,
        action="PATROL_RUN_EXECUTED",
        resource_type="patrol_run",
        resource_id=run.run_code,
        user=current_user,
        details={"urls_analyzed": run.urls_analyzed, "alerts_created": run.alerts_created},
        ip_address=request.client.host if request.client else None,
    )
    return {
        "id": run.id,
        "run_code": run.run_code,
        "urls_analyzed": run.urls_analyzed,
        "duplicates_detected": run.duplicates_detected,
        "alerts_created": run.alerts_created,
        "findings": run.findings,
        "is_simulated": run.is_simulated,
    }
