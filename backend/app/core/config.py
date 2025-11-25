from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "CV-Booster API"
    secret_key: str = "change-me-in-prod"
    access_token_expire_minutes: int = 60 * 12
    algorithm: str = "HS256"


settings = Settings()
