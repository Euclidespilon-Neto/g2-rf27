from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "Culture OS API"
    SECRET_KEY: str = "development-only-change-this-secret-before-deploying"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    REDIS_URL: str = "redis://localhost:6379/0"
    INTENT_ROUTER_URL: str = "http://localhost:8100"
    INTENT_ROUTER_TIMEOUT_SECONDS: float = 45
    # Assistente de IA (docs/assistente-ia.md). Sem chave, o assistente mostra
    # só os indicadores, sem texto da IA.
    GROQ_API_KEY: str = ""
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_ROUTER_MODEL: str = "openai/gpt-oss-20b"
    GROQ_ANSWER_MODEL: str = "openai/gpt-oss-120b"
    GROQ_TIMEOUT_SECONDS: float = 30
    FRONTEND_BASE_URL: str = "http://localhost"
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_FROM_EMAIL: str = "no-reply@cultureos.local"
    SMTP_SECURITY: str = "none"
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_TIMEOUT_SECONDS: float = 10
    PROFILE_PHOTOS_DIR: str = "profile-photos"
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost",
        "http://127.0.0.1",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]

    class Config:
        env_file = ".env"


settings = Settings()
