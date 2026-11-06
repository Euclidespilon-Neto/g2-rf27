from pydantic import BaseModel, EmailStr, Field, model_validator

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenPayload(BaseModel):
    sub: str | None = None


class PasswordResetRequestInput(BaseModel):
    email: EmailStr


class PasswordResetConfirmInput(BaseModel):
    token: str = Field(min_length=32, max_length=128)
    password: str = Field(min_length=6)
    confirm_password: str

    @model_validator(mode="after")
    def validate_password(self):
        if self.password != self.confirm_password:
            raise ValueError("As senhas não conferem.")
        if len(self.password.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no máximo 72 bytes em UTF-8.")
        return self


class MessageResponse(BaseModel):
    message: str
