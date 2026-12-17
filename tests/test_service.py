import asyncio
from datetime import date, datetime

import pytest

from phone_bot.checker import Parsed
from phone_bot.numverify import ApiInfo
from phone_bot.service import DailyCounter, PhoneService, RateLimiter
from phone_bot.storage import Storage


class FakeApi:
    def __init__(self, info=None):
        self.info, self.calls = info or ApiInfo(True, True, "Orange", "mobile", "ES", "Spain"), []

    def lookup(self, e164):
        self.calls.append(e164)
        return self.info


@pytest.fixture
def storage(tmp_path):
    s = Storage(tmp_path / "h.db", now=lambda: datetime(2026, 12, 17, 10, 30))
    yield s
    s.close()


def run(coro):
    return asyncio.run(coro)


def test_check_calls_api_with_e164_and_saves_history(storage):
    api = FakeApi()
    service = PhoneService(storage, api, None)
    result = run(service.check(7, "600123456 ES"))
    assert api.calls == ["+34600123456"] and result.is_active and result.operator == "Orange"
    [rec] = storage.recent(7, 10)
    assert rec.number == "+34 600 12 34 56" and rec.active and rec.carrier == "Orange" and rec.created == "2026-12-17 10:30"


def test_bad_input_is_not_saved_and_does_not_call_the_api(storage):
    api = FakeApi()
    out = run(PhoneService(storage, api, None).check(7, "hello world"))
    assert isinstance(out, Parsed) and out.error == "error_cannot_parse"
    assert api.calls == [] and storage.recent(7, 10) == []


def test_without_api_the_library_answers(storage):
    result = run(PhoneService(storage, None, None).check(7, "+34600123456"))
    assert result.api_note == "no_key" and result.operator_source == "library"


def test_failed_api_falls_back_and_says_so(storage):
    result = run(PhoneService(storage, FakeApi(ApiInfo(False, error="HTTP 500")), None).check(7, "+34600123456"))
    assert result.api_note == "failed" and result.reliability == "medium"


def test_daily_limit_protects_the_quota(storage):
    api = FakeApi()
    day = [date(2026, 12, 17)]
    service = PhoneService(storage, api, None, api_daily_limit=2, today=lambda: day[0])
    notes = [run(service.check(1, "+34600123456")).api_note for _ in range(3)]
    assert notes == ["", "", "limit"] and len(api.calls) == 2
    day[0] = date(2026, 12, 18)
    assert run(service.check(1, "+34600123456")).api_note == ""


def test_daily_counter_zero_means_unlimited():
    c = DailyCounter(0)
    assert all(c.take() for _ in range(1000))


def test_rate_limiter_is_per_user_and_recovers():
    now = [0.0]
    r = RateLimiter(2, 60, clock=lambda: now[0])
    assert r.allow(1) and r.allow(1) and not r.allow(1)
    assert r.allow(2)                      # another user is not affected
    now[0] = 61
    assert r.allow(1)


def test_storage_forget_and_language(storage):
    run(PhoneService(storage, None, None).check(5, "+34600123456"))
    storage.set_lang(5, "en")
    storage.set_lang(5, "ru")
    assert storage.get_lang(5) == "ru" and storage.get_lang(6) is None
    assert storage.forget(5) == 1
    assert storage.recent(5, 10) == [] and storage.get_lang(5) is None
    assert storage.forget(5) == 0
