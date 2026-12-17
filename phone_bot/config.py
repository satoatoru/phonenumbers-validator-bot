from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional


class ConfigError(SystemExit):
    def __init__(self, message: str) -> None:
        super().__init__(f"Configuration error: {message}")


@dataclass(frozen=True)
class Settings:
    bot_token: str = field(repr=False)
    numverify_key: Optional[str] = field(default=None, repr=False)
    numverify_url: str = "https://apilayer.net/api/validate"
    db_path: Path = Path("history.db")
    default_region: Optional[str] = None      # used for numbers typed without "+" and without a country
    allowed_user_ids: frozenset[int] = frozenset()  # empty = open to everyone
    rate_limit_per_minute: int = 10
    api_daily_limit: int = 0                  # 0 = no cap on NumVerify calls per day (all users together)
    history_size: int = 10
    log_file: Optional[Path] = None


def _int(env: Mapping[str, str], name: str, default: int, minimum: int = 0) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ConfigError(f"{name} must be a whole number.")
    if value < minimum:
        raise ConfigError(f"{name} must be at least {minimum}.")
    return value


def load_settings(env: Mapping[str, str] = os.environ) -> Settings:
    token = env.get("BOT_TOKEN", "").strip()
    if not token:
        raise ConfigError("BOT_TOKEN is not set. Copy .env.example to .env and fill it in.")

    region = env.get("DEFAULT_REGION", "").strip().upper() or None
    if region is not None:
        import phonenumbers
        if region not in phonenumbers.SUPPORTED_REGIONS:
            raise ConfigError("DEFAULT_REGION must be a two-letter country code such as ES, US or UA.")

    ids = set()
    for part in env.get("ALLOWED_USER_IDS", "").replace(";", ",").split(","):
        if part.strip():
            try:
                ids.add(int(part))
            except ValueError:
                raise ConfigError("ALLOWED_USER_IDS must be comma-separated numbers.")

    log_file = env.get("LOG_FILE", "").strip()
    return Settings(
        bot_token=token,
        numverify_key=env.get("NUMVERIFY_API_KEY", "").strip() or None,
        numverify_url=env.get("NUMVERIFY_URL", "").strip() or Settings.numverify_url,
        db_path=Path(env.get("DB_PATH", "history.db")),
        default_region=region,
        allowed_user_ids=frozenset(ids),
        rate_limit_per_minute=_int(env, "RATE_LIMIT_PER_MINUTE", 10, 1),
        api_daily_limit=_int(env, "API_DAILY_LIMIT", 0, 0),
        history_size=_int(env, "HISTORY_SIZE", 10, 1),
        log_file=Path(log_file) if log_file else None,
    )
