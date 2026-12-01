"""Limite de tentativas de login.

Conta as falhas recentes por e-mail e por origem. Passado o limite, o login é
recusado com 429 até a janela acabar, mesmo com a senha certa, para que a
força bruta não descubra a senha. Um login certo apaga as falhas daquele
e-mail. E-mail e origem ficam guardados só como HMAC.
"""

import hashlib
import hmac
from datetime import timedelta

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.auth.models import LoginAttempt, utc_now

WINDOW = timedelta(minutes=15)
MAX_FAILURES_PER_EMAIL = 5
MAX_FAILURES_PER_SOURCE = 20
RETENTION = timedelta(days=1)

TOO_MANY_ATTEMPTS = "Muitas tentativas de login. Tente novamente em até 15 minutos."


def _digest(value: str) -> str:
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"), value.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def email_digest(email: str) -> str:
    return _digest(f"login-email:{email.strip().lower()}")


def source_digest(request: Request | None) -> str:
    host = request.client.host if request is not None and request.client else "unknown"
    return _digest(f"login-source:{host}")


def ensure_allowed(db: Session, email: str, request: Request | None) -> None:
    """Recusa com 429 se o e-mail ou a origem passaram do limite de falhas."""
    since = utc_now() - WINDOW
    recent = db.query(LoginAttempt).filter(LoginAttempt.created_at >= since)
    email_failures = recent.filter(LoginAttempt.email_digest == email_digest(email)).count()
    source_failures = recent.filter(
        LoginAttempt.requester_digest == source_digest(request)
    ).count()
    if email_failures >= MAX_FAILURES_PER_EMAIL or source_failures >= MAX_FAILURES_PER_SOURCE:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=TOO_MANY_ATTEMPTS,
            headers={"Retry-After": str(int(WINDOW.total_seconds()))},
        )


def record_failure(db: Session, email: str, request: Request | None) -> None:
    now = utc_now()
    db.query(LoginAttempt).filter(LoginAttempt.created_at < now - RETENTION).delete(
        synchronize_session=False
    )
    db.add(LoginAttempt(
        email_digest=email_digest(email),
        requester_digest=source_digest(request),
        created_at=now,
    ))
    db.commit()


def clear_failures(db: Session, email: str) -> None:
    deleted = db.query(LoginAttempt).filter(
        LoginAttempt.email_digest == email_digest(email)
    ).delete(synchronize_session=False)
    if deleted:
        db.commit()
