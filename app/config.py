from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    bot_token: str = ""
    telegram_webapp_url: str = "https://example.com"
    database_url: str = "sqlite+aiosqlite:///./chess.db"
    stockfish_path: str = "/usr/games/stockfish"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
