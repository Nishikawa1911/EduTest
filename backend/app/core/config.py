from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/edutest_db"
    SECRET_KEY: str = "dev-secret-key-change-in-production-32chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    AI_PROVIDER: str = "demo"  # "gemini", "openai", "demo"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    MAX_UPLOAD_SIZE_MB: int = 25
    UPLOAD_DIR: str = "./app/uploads"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Production: backend құрастырылған frontend-ті (vite build → dist) өзі береді
    FRONTEND_DIST_DIR: str = ""
    # Демо аккаунттың құпиясөзі (бос болса — жергілікті әзірлеуге арналған "password123")
    SEED_DEMO_PASSWORD: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("DATABASE_URL")
    @classmethod
    def _normalize_db_url(cls, v: str) -> str:
        # Render/Heroku/Neon кейде "postgres://" береді — SQLAlchemy 2 тек "postgresql://" қабылдайды
        v = v.strip()
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        return v

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
