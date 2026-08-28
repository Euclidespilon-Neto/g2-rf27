from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Culture OS API"
    #Essa chave vai ir para o .env se quiser pode mudar ^^
    SECRET_KEY: str = "CultureOSSecretKey"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 horas

    class Config:
        env_file = ".env"

settings = Settings()