"""Application settings. The only place that reads environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ENVIRONMENT: str = "development"

    # Database (required). The app connects as `talentflow_app`, a role that cannot bypass RLS.
    DATABASE_URL: str
    # Alembic connects as the table owner (it creates tables, roles and policies).
    # Falls back to DATABASE_URL when unset.
    MIGRATIONS_DATABASE_URL: str | None = None

    # Public web app URL, used to build invitation links.
    FRONTEND_URL: str = "http://localhost:3000"
    INVITE_EXPIRY_DAYS: int = 7

    # Supabase (needed from Week 1 Step 12 onwards)
    SUPABASE_URL: str | None = None
    SUPABASE_JWKS_URL: str | None = None
    SUPABASE_SERVICE_ROLE_KEY: str | None = None
    STORAGE_BUCKET: str = "resumes"

    # AI providers (Week 3). Empty provider = feature off (uploads still extract text).
    LLM_PROVIDER: str | None = None  # "gemini" (tests use a fake)
    LLM_MODEL: str | None = None
    LLM_API_KEY: str | None = None
    LLM_TIMEOUT_SECONDS: float = 30.0  # per attempt; normal answers take 2-8 s
    # Busy/timeout errors (Gemini free tier: 503 "high demand") are retried, then the
    # fallback models are tried in order. Comma-separated, e.g. "gemini-3.5-flash".
    LLM_FALLBACK_MODELS: str = ""
    LLM_RETRIES: int = 2
    LLM_RETRY_BASE_SECONDS: float = 1.5
    EMBEDDING_PROVIDER: str | None = None  # "gemini"
    EMBEDDING_MODEL: str | None = None
    EMBEDDING_API_KEY: str | None = None
    # Fixed by the database column type vector(768). Changing it needs a migration.
    EMBEDDING_DIMENSIONS: int = 768

    # Limits
    MAX_UPLOAD_MB: int = 10
    MAX_PDF_PAGES: int = 20
    ORG_DAILY_PROCESSING_LIMIT: int = 100
    SIGNED_URL_TTL_SECONDS: int = 300  # architecture: signed URLs live <= 5 minutes

    # Background worker (in-process, Postgres-backed queue)
    WORKER_ENABLED: bool = True
    WORKER_POLL_SECONDS: float = 2.0
    WORKER_RETRY_BASE_SECONDS: float = 10.0  # retry delays: 10s, 20s, 40s...
    # How often the worker queues retention purges for organizations that set a period.
    RETENTION_CHECK_HOURS: float = 6.0

    # Rate limits (per user, per process). Off in tests except where a test turns them on.
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_UPLOADS_PER_MINUTE: int = 30
    RATE_LIMIT_AI_PER_MINUTE: int = 10
    RATE_LIMIT_INVITES_PER_HOUR: int = 20

    # HTTP / monitoring
    CORS_ORIGINS: str = "http://localhost:3000"  # comma-separated
    SENTRY_DSN: str | None = None

    @property
    def migrations_database_url(self) -> str:
        return self.MIGRATIONS_DATABASE_URL or self.DATABASE_URL

    @property
    def supabase_issuer(self) -> str | None:
        return f"{self.SUPABASE_URL.rstrip('/')}/auth/v1" if self.SUPABASE_URL else None

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # values come from env


settings = get_settings()
