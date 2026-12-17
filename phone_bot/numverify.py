"""NumVerify (apilayer) client. Optional: without a key the bot uses the library data only."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

import requests

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ApiInfo:
    success: bool
    valid: bool = False
    carrier: str = ""
    line_type: str = ""        # lower case: mobile | landline | ...
    country_code: str = ""     # two letters
    country_name: str = ""
    location: str = ""
    error: str = ""            # for the log only, never shown to the user


def parse_response(data: Any) -> ApiInfo:
    if not isinstance(data, dict):
        return ApiInfo(False, error="unexpected response")
    if data.get("success") is False:
        info = data.get("error") or {}
        return ApiInfo(False, error=str(info.get("info") or info.get("type") or "API error"))

    def text(key: str) -> str:
        value = data.get(key)
        value = "" if value is None else str(value).strip()
        return "" if value.lower() == "none" else value

    return ApiInfo(True, bool(data.get("valid")), text("carrier"), text("line_type").lower(),
                   text("country_code").upper(), text("country_name"), text("location"))


class NumVerify:
    def __init__(self, api_key: str, url: str, session: Optional[requests.Session] = None, timeout: int = 10) -> None:
        self._key, self._url, self._timeout = api_key, url, timeout
        self._session = session or requests.Session()

    def lookup(self, e164: str) -> ApiInfo:
        """Blocking call: run it in a thread. Never raises; a failure is an ApiInfo with success=False."""
        try:
            response = self._session.get(self._url, params={"access_key": self._key, "number": e164, "format": 1},
                                         timeout=self._timeout)
            if response.status_code != 200:
                return ApiInfo(False, error=f"HTTP {response.status_code}")
            return parse_response(response.json())
        except requests.RequestException as exc:
            # The exception text can contain the URL and with it the key: log only its type.
            return ApiInfo(False, error=type(exc).__name__)
        except ValueError:
            return ApiInfo(False, error="not JSON")
