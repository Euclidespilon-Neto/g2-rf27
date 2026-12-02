import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import Column, DateTime, ForeignKey, String

from app.shared.db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class PasswordResetRequest(Base):
    __tablename__ = "password_reset_requests"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email_digest = Column(String(64), nullable=False, index=True)
    requester_digest = Column(String(64), nullable=False, index=True)
    token_digest = Column(String(64), nullable=False, unique=True, index=True)
    user_id = Column(String, ForeignKey("employees.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = Column(DateTime, nullable=False, default=utc_now)
    expires_at = Column(DateTime, nullable=False, default=lambda: utc_now() + timedelta(minutes=30))
    consumed_at = Column(DateTime, nullable=True)


class LoginAttempt(Base):
    """Tentativa de login que falhou, usada para limitar a força bruta.

    O e-mail e a origem ficam só como HMAC, como nos pedidos de redefinição.
    """

    __tablename__ = "login_attempts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email_digest = Column(String(64), nullable=False, index=True)
    requester_digest = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=utc_now, index=True)
