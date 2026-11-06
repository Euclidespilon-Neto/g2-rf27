from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
import bcrypt
from app.core.config import settings

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 horas

def verify_password(plain_password: str, hashed_password: str) -> bool:
    password = plain_password.encode("utf-8")
    if len(password) > 72:
        return False
    try:
        return bcrypt.checkpw(password, hashed_password.encode("ascii"))
    except (ValueError, TypeError):
        return False

def get_password_hash(password: str) -> str:
    encoded_password = password.encode("utf-8")
    if len(encoded_password) > 72:
        raise ValueError("A senha deve ter no máximo 72 bytes em UTF-8.")
    return bcrypt.hashpw(encoded_password, bcrypt.gensalt()).decode("ascii")

def create_access_token(subject: str, expires_delta: Optional[timedelta] = None, version: int = 0) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {"exp": expire, "sub": str(subject), "ver": version}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
