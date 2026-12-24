from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.security import create_access_token, get_current_user, verify_password
from app.db.models import User
from app.db.schemas import LoginRequest, TokenResponse, UserOut
from app.db.session import get_db

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    ip = request.client.host if request.client else None
    if not user or not verify_password(payload.password, user.hashed_password):
        log_audit(
            db,
            action="AUTH_LOGIN_FAILED",
            resource_type="user",
            resource_id=payload.username,
            details={"reason": "invalid_credentials"},
            ip_address=ip,
            status="failure",
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.username, role=user.role)
    log_audit(db, action="AUTH_LOGIN_SUCCESS", resource_type="user", resource_id=str(user.id), user=user, ip_address=ip)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.post("/logout")
def logout(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    log_audit(
        db,
        action="AUTH_LOGOUT",
        resource_type="user",
        resource_id=str(current_user.id),
        user=current_user,
        ip_address=request.client.host if request.client else None,
    )
    return {"message": "Logged out successfully"}
