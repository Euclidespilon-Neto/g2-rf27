from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core import security
from app.modules.auth.schemas import Token, LoginRequest
from app.modules.people.models import Employee
from app.shared.db import get_db

router = APIRouter(prefix="/auth", tags=["Autenticação"])


def authenticate(email: str, password: str, db: Session) -> Token:
    user = db.query(Employee).filter(Employee.email == email).first()
    if (
        user is None
        or not user.is_active
        or not security.verify_password(password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = security.create_access_token(subject=user.id)
    return Token(access_token=token)


@router.post("/login", response_model=Token)
async def login_swagger(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    return authenticate(form_data.username, form_data.password, db)


@router.post("/login/json", response_model=Token)
async def login_json(payload: LoginRequest, db: Session = Depends(get_db)):
    return authenticate(payload.email, payload.password, db)