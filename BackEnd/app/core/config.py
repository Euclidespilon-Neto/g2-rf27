from pydantic_settings import BaseSettings

DEVELOPMENT_SECRET_KEY = "development-only-change-this-secret-before-deploying"
# Valores públicos (código e .env.example) que nunca podem assinar tokens de verdade.
INSECURE_SECRET_KEYS = {DEVELOPMENT_SECRET_KEY, "replace-with-a-long-random-secret"}
MIN_SECRET_KEY_LENGTH = 32


class Settings(BaseSettings):
    PROJECT_NAME: str = "Culture OS API"
    # "development" aceita a chave padrão; qualquer outro valor exige uma chave própria.
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = DEVELOPMENT_SECRET_KEY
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


class InsecureSecretKeyError(RuntimeError):
    pass


def ensure_secret_key_is_safe(config: Settings) -> None:
    """Impede o backend de subir fora do desenvolvimento com uma chave pública.

    A mensagem não repete nenhum valor do .env, para não vazar segredos no log.
    """
    if config.ENVIRONMENT.strip().lower() == "development":
        return
    if config.SECRET_KEY in INSECURE_SECRET_KEYS or len(config.SECRET_KEY) < MIN_SECRET_KEY_LENGTH:
        raise InsecureSecretKeyError(
            f"SECRET_KEY insegura para o ambiente {config.ENVIRONMENT!r}: defina uma chave "
            f"aleatória própria com pelo menos {MIN_SECRET_KEY_LENGTH} caracteres no .env "
            "(por exemplo, a saída de: python -c \"import secrets; print(secrets.token_urlsafe(48))\")."
        )


settings = Settings()
ensure_secret_key_is_safe(settings)
