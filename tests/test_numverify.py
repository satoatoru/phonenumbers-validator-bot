import requests

from phone_bot.numverify import NumVerify, parse_response


class Resp:
    def __init__(self, status=200, data=None, bad_json=False):
        self.status_code, self._data, self._bad = status, data, bad_json

    def json(self):
        if self._bad:
            raise ValueError("no json")
        return self._data


class Session:
    def __init__(self, response=None, exc=None):
        self.response, self.exc, self.calls = response, exc, []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params, timeout))
        if self.exc:
            raise self.exc
        return self.response


def client(session):
    return NumVerify("KEY", "https://example.invalid/validate", session)


OK = {"valid": True, "carrier": "Orange", "line_type": "Mobile", "country_code": "fr", "country_name": "France", "location": "Paris"}


def test_success_is_normalised():
    session = Session(Resp(data=OK))
    info = client(session).lookup("+33600000000")
    assert (info.success, info.valid, info.carrier, info.line_type, info.country_code) == (True, True, "Orange", "mobile", "FR")
    url, params, timeout = session.calls[0]
    assert params["number"] == "+33600000000" and params["access_key"] == "KEY" and timeout == 10


def test_none_and_empty_carrier_become_empty():
    for carrier in (None, "", "None", "  "):
        assert parse_response({**OK, "carrier": carrier}).carrier == ""


def test_api_error_payload():
    info = parse_response({"success": False, "error": {"code": 101, "info": "invalid access key"}})
    assert not info.success and "invalid access key" in info.error


def test_http_error_timeout_and_garbage_never_raise():
    assert not client(Session(Resp(status=500))).lookup("+1").success
    assert not client(Session(exc=requests.Timeout("slow"))).lookup("+1").success
    assert not client(Session(Resp(bad_json=True))).lookup("+1").success
    assert not parse_response(["not", "a", "dict"]).success


def test_error_text_does_not_contain_the_key_or_url():
    exc = requests.ConnectionError("HTTPSConnectionPool: https://example.invalid/validate?access_key=KEY failed")
    info = client(Session(exc=exc)).lookup("+1")
    assert "KEY" not in info.error and "example.invalid" not in info.error
