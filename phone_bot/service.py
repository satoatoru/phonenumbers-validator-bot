from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque
from datetime import date
from typing import Callable, Optional, Union

from .checker import CheckResult, Parsed, combine, lib_info, parse_input
from .numverify import ApiInfo, NumVerify
from .storage import Record, Storage


class RateLimiter:
    """At most `limit` calls per user within `window` seconds."""

    def __init__(self, limit: int, window: float = 60.0, clock: Callable[[], float] = time.monotonic) -> None:
        self._limit, self._window, self._clock = limit, window, clock
        self._calls: dict[int, deque[float]] = defaultdict(deque)

    def allow(self, user_id: int) -> bool:
        now = self._clock()
        calls = self._calls[user_id]
        while calls and now - calls[0] >= self._window:
            calls.popleft()
        if len(calls) >= self._limit:
            return False
        calls.append(now)
        return True


class DailyCounter:
    """Counts NumVerify calls per calendar day, so a free plan's quota is not burnt in one afternoon."""

    def __init__(self, limit: int, today: Callable[[], date] = date.today) -> None:
        self._limit, self._today = limit, today
        self._day, self._count = today(), 0

    def take(self) -> bool:
        if self._today() != self._day:
            self._day, self._count = self._today(), 0
        if self._limit and self._count >= self._limit:
            return False
        self._count += 1
        return True


class PhoneService:
    def __init__(self, storage: Storage, api: Optional[NumVerify], default_region: Optional[str],
                 api_daily_limit: int = 0, today: Callable[[], date] = date.today) -> None:
        self.storage = storage
        self._api = api
        self._region = default_region
        self._quota = DailyCounter(api_daily_limit, today)

    async def check(self, user_id: int, text: str) -> Union[Parsed, CheckResult]:
        """Returns Parsed(error=...) for input that is not a number, otherwise the full result (and saves it)."""
        parsed = parse_input(text, self._region)
        if parsed.number is None:
            return parsed

        api: Optional[ApiInfo] = None
        note = ""
        if self._api is None:
            note = "no_key"
        elif not self._quota.take():
            note = "limit"
        else:
            e164 = lib_info(parsed.number).e164
            api = await asyncio.to_thread(self._api.lookup, e164)
            if not api.success:
                note = "failed"
        result = combine(parsed.number, api, note)
        await asyncio.to_thread(self.storage.add, user_id, Record(
            number=result.lib.international, valid=result.lib.valid, active=result.is_active,
            carrier=result.operator, region=result.lib.region, country_name=result.lib.country_name,
            type_key=result.lib.type_key, created=""))
        return result
