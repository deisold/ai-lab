"""Load and validate LM Studio chat configuration."""

import os

from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr, field_validator

from .paths import PROJECT_ROOT


class Settings(BaseModel):
    base_url: str = "http://localhost:1235/v1"
    model: str = Field(min_length=1)
    api_key: SecretStr = SecretStr("lm-studio")
    timeout: float = Field(default=120, gt=0)

    @field_validator("base_url")
    @classmethod
    def explicit_endpoint(cls, value: str) -> str:
        from urllib.parse import urlparse
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Model base URL must be an explicit HTTP(S) URL")
        return value

    @field_validator("model")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Model identifier must not be blank")
        return value


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    return Settings(
        base_url=os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1235/v1"),
        model=os.getenv("LM_STUDIO_MODEL", ""),
        api_key=SecretStr(os.getenv("LM_STUDIO_API_KEY", "lm-studio")),
        timeout=float(os.getenv("LM_STUDIO_TIMEOUT", "120")),
    )
