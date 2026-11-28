from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./iot_sentinel.db"
    nvd_api_key: str = ""
    http_timeout_seconds: float = 15
    nmap_timeout_seconds: int = 300
    log_level: str = "INFO"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
