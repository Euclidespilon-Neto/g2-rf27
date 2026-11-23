from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.modules.permissions.catalog import PERMISSIONS
from app.modules.permissions.service import effective_permissions
from app.shared.db import get_db
from app.shared.dependencies import get_current_user


def require_permission(key: str):
    if key not in PERMISSIONS:
        raise ValueError(f"Permissão inexistente: {key}")

    def dependency(
        db: Session = Depends(get_db),
        current_user: dict = Depends(get_current_user),
    ) -> dict:
        if key not in effective_permissions(db, current_user):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Permissão necessária: {PERMISSIONS[key]}.",
            )
        db.info["audit_actor_id"] = current_user["user_id"]
        return current_user

    return dependency
