from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from secrets import token_urlsafe


class Settings(BaseSettings):
    # App
    APP_NAME: str = "IT Helpdesk AI"
    DEBUG: bool = False
    MONITOR_ENABLED: bool = False
    LOCAL_DEMO: bool = False
    DEMO_CONTROLS_ENABLED: bool = False
    MONITOR_INTERVAL_SECONDS: int = Field(default=10, ge=1)

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5433/helpdesk"
    DATABASE_URL_SYNC: str = "postgresql://postgres:postgres@localhost:5433/helpdesk"

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_postgres(cls, value: str) -> str:
        if value.startswith(("postgres://", "postgresql://")):
            from sqlalchemy.engine import make_url
            url = make_url(value)
            query = dict(url.query)
            query.pop("channel_binding", None)
            query.pop("sslmode", None)
            query["ssl"] = "verify-full"
            return url.set(drivername="postgresql+asyncpg", query=query).render_as_string(hide_password=False)
        return value

    # Groq
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"

    # ChromaDB
    CHROMA_COLLECTION: str = "helpdesk_kb"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_ENABLED: bool = False

    # Auth
    SECRET_KEY: str = Field(default_factory=lambda: token_urlsafe(48))
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    # Escalation
    ESCALATION_THRESHOLD: float = 0.70

    # HuggingFace datasets
    DOWNLOAD_REFERENCE_DATASETS: bool = False
    BITEXT_DATASET: str = "bitext/Bitext-customer-support-llm-chatbot-training-dataset"
    TICKETS_DATASET: str = "Console-AI/IT-helpdesk-synthetic-tickets"

    @field_validator("SECRET_KEY")
    @classmethod
    def use_ephemeral_key_if_empty(cls, value: str) -> str:
        return value or token_urlsafe(48)

    class Config:
        env_file = ".env"
        extra = "ignore"       # ← this line is the actual fix


settings = Settings()
