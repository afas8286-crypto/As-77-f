from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "LUNA AI"
    app_version: str = "0.8.2"
    database_path: str = "./data/luna.db"
    # Never commit real credentials. Configure these through the hosting provider's secret store.
    bale_bot_token: str = ""
    bale_webhook_secret: str = ""
    bale_webhook_url: str = ""
    admin_api_key: str = ""
    # Optional fal.ai server-side key; never expose this value to the browser or chat.
    fal_key: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
