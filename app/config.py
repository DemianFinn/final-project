from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    calendar_base_url: str

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()