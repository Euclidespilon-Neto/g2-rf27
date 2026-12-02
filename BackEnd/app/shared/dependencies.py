import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from app.core.config import settings
from app.core.security import ALGORITHM
from app.modules.people.models import Employee
from app.shared.db import get_db
from sqlalchemy.orm import Session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

HR_ROLES = {"admin", "hr", "rh"}

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar as credenciais",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not isinstance(user_id, str) or not user_id:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    user = db.query(Employee).filter(Employee.id == user_id).first()
    if user is None or not user.is_active:
        raise credentials_exception
    if payload.get("ver", 0) != getattr(user, "auth_version", 0):
        raise credentials_exception

    return {
        "user_id": user.id,
        "email": user.email,
        "role": user.role,
        "sub": user.email,
    }


async def get_admin_user(
    current_user: dict = Depends(get_current_user),
):
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permissão de administrador necessária.",
        )
    return current_user


async def get_hr_user(
    current_user: dict = Depends(get_current_user),
):
    if str(current_user.get("role", "")).lower() not in HR_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permissão de RH necessária.",
        )
    return current_user
