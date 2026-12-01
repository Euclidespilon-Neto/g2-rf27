import hashlib
import hmac
import secrets
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import settings
from app.modules.auth import throttle
from app.modules.auth.mail import send_password_changed, send_password_reset
from app.modules.auth.models import PasswordResetRequest, utc_now
from app.modules.auth.schemas import (
    LoginRequest, MessageResponse, PasswordResetConfirmInput,
    PasswordResetRequestInput, Token,
)
from app.modules.people.models import Employee
from app.shared.db import get_db

router = APIRouter(prefix="/auth", tags=["Autenticação"])


def authenticate(email: str, password: str, db: Session, request: Request | None = None) -> Token:
    throttle.ensure_allowed(db, email, request)
    user = db.query(Employee).filter(Employee.email == email).first()
    if (
        user is None
        or not user.is_active
        or not security.verify_password(password, user.hashed_password)
    ):
        throttle.record_failure(db, email, request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    throttle.clear_failures(db, email)
    token = security.create_access_token(subject=user.id, version=user.auth_version)
    return Token(access_token=token)


@router.post("/login", response_model=Token)
async def login_swagger(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    return authenticate(form_data.username, form_data.password, db, request)


@router.post("/login/json", response_model=Token)
async def login_json(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    return authenticate(payload.email, payload.password, db, request)


def _digest(value: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).hexdigest()


@router.post("/password-reset/request", response_model=MessageResponse)
def request_password_reset(
    payload: PasswordResetRequestInput,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    generic = MessageResponse(
        message="Se o e-mail estiver cadastrado, você receberá um link para redefinir sua senha."
    )
    email = str(payload.email).strip().lower()
    email_digest = _digest(f"email:{email}")
    requester_digest = _digest(f"source:{request.client.host if request.client else 'unknown'}")
    since = utc_now() - timedelta(hours=1)

    email_count = db.query(PasswordResetRequest).filter(
        PasswordResetRequest.email_digest == email_digest,
        PasswordResetRequest.created_at >= since,
    ).count()
    source_count = db.query(PasswordResetRequest).filter(
        PasswordResetRequest.requester_digest == requester_digest,
        PasswordResetRequest.created_at >= since,
    ).count()
    if email_count >= 3 or source_count >= 20:
        return generic

    user = db.query(Employee).filter(func.lower(Employee.email) == email).first()
    token = secrets.token_urlsafe(32)
    now = utc_now()
    db.add(PasswordResetRequest(
        email_digest=email_digest,
        requester_digest=requester_digest,
        token_digest=_digest(f"token:{token}"),
        user_id=user.id if user and user.is_active else None,
        created_at=now,
        expires_at=now + timedelta(minutes=30),
    ))
    db.commit()

    if user and user.is_active:
        background_tasks.add_task(send_password_reset, user.email, token)
    return generic


@router.post("/password-reset/confirm", response_model=MessageResponse)
def confirm_password_reset(
    payload: PasswordResetConfirmInput,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    now = utc_now()
    reset_request = db.query(PasswordResetRequest).filter(
        PasswordResetRequest.token_digest == _digest(f"token:{payload.token}"),
        PasswordResetRequest.user_id.is_not(None),
        PasswordResetRequest.consumed_at.is_(None),
        PasswordResetRequest.expires_at > now,
    ).with_for_update().first()
    if reset_request is None:
        raise HTTPException(status_code=400, detail="Link inválido ou vencido.")

    user = db.get(Employee, reset_request.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=400, detail="Link inválido ou vencido.")

    user.hashed_password = security.get_password_hash(payload.password)
    user.auth_version += 1
    db.query(PasswordResetRequest).filter(
        PasswordResetRequest.user_id == user.id,
        PasswordResetRequest.consumed_at.is_(None),
    ).update({PasswordResetRequest.consumed_at: now}, synchronize_session=False)
    db.commit()
    background_tasks.add_task(send_password_changed, user.email)
    return MessageResponse(message="Senha alterada. Entre com a nova senha.")
