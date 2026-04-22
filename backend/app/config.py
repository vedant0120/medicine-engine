from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/medicine_engine"
    REDIS_URL: str = "redis://localhost:6379/0"
    TYPESENSE_HOST: str = "localhost"
    TYPESENSE_PORT: int = 8108
    TYPESENSE_API_KEY: str = "xyz"
    GOOGLE_MAPS_API_KEY: str = ""
    JWT_SECRET_KEY: str = "dev-secret-change-in-production"
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""
    RAZORPAY_PLUS_PLAN_ID: str = "plan_plus"
    RAZORPAY_FAMILY_PLAN_ID: str = "plan_family"
    RESEND_API_KEY: str = ""
    VAPID_PRIVATE_KEY: str = ""
    VAPID_PUBLIC_KEY: str = ""
    VAPID_EMAIL: str = ""
    DEBUG: bool = False


settings = Settings()
