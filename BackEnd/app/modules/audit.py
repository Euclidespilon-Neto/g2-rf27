import uuid
from datetime import datetime

from fastapi.encoders import jsonable_encoder
from sqlalchemy import Column, DateTime, JSON, String
from sqlalchemy.orm import Session

from app.shared.db import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    actor_id = Column(String, nullable=False, index=True)
    action = Column(String(80), nullable=False)
    entity_type = Column(String(40), nullable=False, index=True)
    entity_id = Column(String, nullable=False)
    before = Column(JSON, nullable=True)
    after = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)


def snapshot(item) -> dict:
    return {column.key: getattr(item, column.key) for column in item.__table__.columns}


def _safe(value):
    hidden = ("password", "cpf", "phone", "birth_date", "token", "feedback", "answer", "comment", "note")
    if isinstance(value, dict):
        return {
            key: ("[redigido]" if item is not None else None)
            if any(part in key.lower() for part in hidden)
            else _safe(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_safe(item) for item in value]
    return jsonable_encoder(value)


def record_audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: str,
    before,
    after,
    actor_id: str | None = None,
) -> None:
    actor_id = actor_id or db.info.get("audit_actor_id")
    if not actor_id:
        raise RuntimeError("Não foi identificado o autor da ação auditada.")
    db.add(AuditLog(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before=_safe(before),
        after=_safe(after),
    ))
