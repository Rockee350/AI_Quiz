from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # Database (prefer env-supplied; fallback builds Supabase DSN if parts provided)
    database_url: Optional[str] = None
    supabase_host: Optional[str] = None  # e.g. igogedwvwpspmegtzeeo.supabase.co
    supabase_port: int = 5432
    supabase_db: str = "postgres"
    supabase_user: Optional[str] = None  # e.g. postgres
    supabase_password: Optional[str] = None  # service role password
    require_ssl: bool = False
    
    # JWT
    jwt_secret_key: str 
    jwt_refresh_secret_key: str 
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    
    # Gemini AI
    gemini_api_key: str = str
    
    # CORS
    frontend_url: str = "http://localhost:3000"
    allowed_origins: list = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    # App
    app_name: str = "AI-Enhanced Quiz Generator"
    debug: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = False

    def model_post_init(self, __context: object) -> None:
        # If DATABASE_URL provided, honor it (normalize if needed). Otherwise, try to build from Supabase parts.
        if not self.database_url:
            if self.supabase_host and self.supabase_user and self.supabase_password:
                base_url = (
                    f"postgresql+asyncpg://{self.supabase_user}:{self.supabase_password}"
                    f"@{self.supabase_host}:{self.supabase_port}/{self.supabase_db}"
                )
                if self.require_ssl:
                    # Append sslmode=require if not present
                    base_url = base_url + ("?sslmode=require")
                self.database_url = base_url
            else:
                # Local dev fallback (previous default)
                raise ValueError("DATABASE_URL is missing from .env")

        # Normalize URL scheme if user provided a synchronous DSN (postgres:// or postgresql://)
        if self.database_url and self.database_url.startswith("postgres://"):
            self.database_url = self.database_url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif self.database_url and self.database_url.startswith("postgresql://"):
            self.database_url = self.database_url.replace("postgresql://", "postgresql+asyncpg://", 1)

        # Ensure sslmode=require present if require_ssl is enabled and host seems external
        if self.database_url and self.require_ssl and "sslmode=" not in self.database_url:
            separator = "&" if "?" in self.database_url else "?"
            self.database_url = f"{self.database_url}{separator}sslmode=require"


# Global settings instance
settings = Settings()
