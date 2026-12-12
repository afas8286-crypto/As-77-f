from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "VØRAX"
    app_version: str = "0.9.5"
    database_path: str = "./data/vorax.db"
    # Never commit real credentials. Configure these through the hosting provider's secret store.
    bale_bot_token: str = ""
    bale_webhook_secret: str = ""
    bale_webhook_url: str = ""
    admin_api_key: str = ""
    # Comma-separated trusted Bale user IDs for group settings.
    group_admin_ids: str = ""
    # Optional server-side key; never expose it to the browser or chat.
    fal_key: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
