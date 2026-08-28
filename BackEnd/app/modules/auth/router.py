from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from app.core import security
from app.modules.auth.schemas import Token, LoginRequest

router = APIRouter(prefix="/auth", tags=["Autenticação"])

# Login compatível com a documentação do Swagger (OAuth2)
@router.post("/login", response_model=Token)
async def login_swagger(form_data: OAuth2PasswordRequestForm = Depends()):
    # TODO: Substituir pela busca no banco de dados futuramente
    if form_data.username != "admin@cultureos.com" or form_data.password != "123456":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = security.create_access_token(subject="user_id_123")
    return {"access_token": access_token, "token_type": "bearer"}

# Login via JSON no corpo da requisição (para consumo do FrontEnd)
@router.post("/login/json", response_model=Token)
async def login_json(payload: LoginRequest):
    if payload.email != "admin@cultureos.com" or payload.password != "123456":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
        )
    
    access_token = security.create_access_token(subject="user_id_123")
    return {"access_token": access_token, "token_type": "bearer"}