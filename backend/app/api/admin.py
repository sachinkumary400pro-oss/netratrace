import platform
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.config import settings
from app.core.security import get_current_user, hash_password, require_admin
from app.db.models import (
    Alert,
    AuditLog,
    Complaint,
    Evidence,
    Indicator,
    Investigation,
    RelationshipEdge,
    Report,
    SystemSetting,
    User,
    Website,
)
from app.db.schemas import SystemSettingUpdate, UserCreate, UserOut, UserUpdate
from app.db.session import get_db
from app.services.extractor import nlp_engine_status
from app.services.ollama_client import check_ollama_health

router = APIRouter(prefix="/api/admin", tags=["Administration"])


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return db.query(User).order_by(User.created_at.asc()).all()


@router.post("/users", response_model=UserOut)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if db.query(User).filter(User.username == payload.username.strip()).first():
        raise HTTPException(status_code=400, detail="Username already exists")
    if db.query(User).filter(User.email == payload.email.strip()).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    u = User(
        username=payload.username.strip(),
        email=payload.email.strip(),
        full_name=payload.full_name.strip(),
        badge_number=payload.badge_number,
        department=payload.department,
        role=payload.role,
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    log_audit(
        db,
        action="USER_CREATED",
        resource_type="user",
        resource_id=str(u.id),
        user=admin,
        details={"username": u.username, "role": u.role},
        ip_address=request.client.host if request.client else None,
    )
    return u


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.full_name is not None:
        u.full_name = payload.full_name
    if payload.email is not None:
        u.email = payload.email
    if payload.badge_number is not None:
        u.badge_number = payload.badge_number
    if payload.department is not None:
        u.department = payload.department
    if payload.role is not None:
        u.role = payload.role
    if payload.is_active is not None:
        if u.id == admin.id and not payload.is_active:
            raise HTTPException(status_code=400, detail="Cannot deactivate your own account")
        u.is_active = payload.is_active
    if payload.password:
        u.hashed_password = hash_password(payload.password)
    db.commit()
    db.refresh(u)
    log_audit(
        db,
        action="USER_UPDATED",
        resource_type="user",
        resource_id=str(u.id),
        user=admin,
        details={"role": u.role, "is_active": u.is_active},
        ip_address=request.client.host if request.client else None,
    )
    return u


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 100,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(300, limit)).all()
    return [
        {
            "id": l.id,
            "username": l.username,
            "role": l.role,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "status": l.status,
            "ip_address": l.ip_address,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.get("/settings")
def get_settings_list(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.key.asc()).all()
    return [
        {
            "key": r.key,
            "value": r.value,
            "description": r.description,
            "updated_at": r.updated_at.isoformat(),
        }
        for r in rows
    ]


@router.put("/settings/{key}")
def update_setting(
    key: str,
    payload: SystemSettingUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    r = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if r:
        r.value = payload.value
        if payload.description is not None:
            r.description = payload.description
    else:
        r = SystemSetting(key=key, value=payload.value, description=payload.description)
        db.add(r)
    db.commit()
    log_audit(
        db,
        action="SYSTEM_SETTING_UPDATED",
        resource_type="system_setting",
        resource_id=key,
        user=admin,
        ip_address=request.client.host if request.client else None,
    )
    return {"updated": True, "key": key, "value": payload.value}


@router.get("/health-monitor")
def health_monitor(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    db_size_kb = 0.0
    if settings.is_sqlite:
        db_file = Path(settings.DATABASE_URL.replace("sqlite:///", ""))
        if db_file.exists():
            db_size_kb = round(db_file.stat().st_size / 1024.0, 1)

    return {
        "application": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "python_version": platform.python_version(),
        "os": platform.platform(),
        "database": {
            "status": "healthy" if db_ok else "error",
            "dialect": "sqlite" if settings.is_sqlite else "postgresql",
            "size_kb": db_size_kb,
            "tables": {
                "users": db.query(User).count(),
                "complaints": db.query(Complaint).count(),
                "indicators": db.query(Indicator).count(),
                "websites": db.query(Website).count(),
                "investigations": db.query(Investigation).count(),
                "relationships": db.query(RelationshipEdge).count(),
                "evidence": db.query(Evidence).count(),
                "reports": db.query(Report).count(),
                "alerts": db.query(Alert).count(),
                "audit_logs": db.query(AuditLog).count(),
            },
        },
        "ai_engine": {
            "ollama": check_ollama_health(),
            "nlp": nlp_engine_status(),
            "local_only_processing": True,
        },
        "security": {
            "jwt_auth": True,
            "rbac_enabled": True,
            "ssrf_protection": not settings.ALLOW_PRIVATE_TARGETS,
            "rate_limit_rpm": settings.RATE_LIMIT_REQUESTS_PER_MINUTE,
            "max_upload_mb": settings.MAX_UPLOAD_SIZE_MB,
        },
    }
