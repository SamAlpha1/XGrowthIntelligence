from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    x_username: str
    x_bearer_token: str
    request_timeout_seconds: float = 15.0
    max_retries: int = 2

    def __post_init__(self) -> None:
        if not isinstance(self.x_username, str) or not re.fullmatch(r"[A-Za-z0-9_]{1,15}", self.x_username):
            raise ValueError("X_USERNAME must be a valid X username (1-15 letters, digits, or underscores)")
        if not isinstance(self.x_bearer_token, str) or not self.x_bearer_token.strip():
            raise ValueError("X_BEARER_TOKEN is required")
        timeout = self.request_timeout_seconds
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("request_timeout_seconds must be a finite positive number")
        retries = self.max_retries
        if isinstance(retries, bool) or not isinstance(retries, int) or not 0 <= retries <= 5:
            raise ValueError("max_retries must be an integer between 0 and 5")

    @classmethod
    def from_env(cls) -> "Settings":
        username = os.getenv("X_USERNAME", "").strip().lstrip("@")
        token = os.getenv("X_BEARER_TOKEN", "").strip()
        if not username:
            raise RuntimeError("X_USERNAME is required")
        if not token:
            raise RuntimeError("X_BEARER_TOKEN is required")
        try:
            return cls(x_username=username, x_bearer_token=token)
        except ValueError as exc:
            raise RuntimeError(str(exc)) from exc
