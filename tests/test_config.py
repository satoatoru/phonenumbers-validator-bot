import pytest

from phone_bot.config import ConfigError, load_settings


def test_defaults():
    s = load_settings({"BOT_TOKEN": "t"})
    assert s.numverify_key is None and s.default_region is None and s.allowed_user_ids == frozenset()
    assert s.rate_limit_per_minute == 10


def test_secrets_are_hidden_from_repr():
    s = load_settings({"BOT_TOKEN": "SECRET-TOKEN", "NUMVERIFY_API_KEY": "SECRET-KEY"})
    assert "SECRET" not in repr(s)


def test_values_are_read_and_validated():
    s = load_settings({"BOT_TOKEN": "t", "DEFAULT_REGION": "es", "ALLOWED_USER_IDS": "1, 2;3", "API_DAILY_LIMIT": "50"})
    assert s.default_region == "ES" and s.allowed_user_ids == {1, 2, 3} and s.api_daily_limit == 50


@pytest.mark.parametrize("env", [{}, {"DEFAULT_REGION": "ZZ"}, {"ALLOWED_USER_IDS": "a"}, {"RATE_LIMIT_PER_MINUTE": "0"},
                                 {"API_DAILY_LIMIT": "-1"}])
def test_bad_config(env):
    with pytest.raises(ConfigError):
        load_settings({"BOT_TOKEN": "t", **env} if env else {})
