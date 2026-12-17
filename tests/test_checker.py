import phonenumbers
import pytest

from phone_bot.checker import combine, check_suspicious, lib_info, operators_match, parse_input
from phone_bot.numverify import ApiInfo


@pytest.mark.parametrize("text", ["+34 600 123 456", "600123456 ES", "0034600123456", "+34-600-123-456", "600123456 es"])
def test_spanish_number_in_every_format(text):
    parsed = parse_input(text)
    assert parsed.error is None
    info = lib_info(parsed.number)
    assert info.e164 == "+34600123456" and info.region == "ES" and info.valid and info.type_key == "mobile"


def test_us_and_uk_with_country_suffix():
    assert lib_info(parse_input("4155552671 US").number).e164 == "+14155552671"
    assert lib_info(parse_input("020 7946 0958 GB").number).e164 == "+442079460958"


def test_default_region_is_used_only_when_configured():
    assert parse_input("(415) 555-2671").error == "error_need_region"
    assert lib_info(parse_input("(415) 555-2671", "US").number).e164 == "+14155552671"
    # an explicit "+" wins over the default region
    assert lib_info(parse_input("+34600123456", "US").number).region == "ES"


@pytest.mark.parametrize("text,error", [
    ("", "error_input_too_short"), ("123", "error_input_too_short"),
    ("hello world", "error_cannot_parse"), ("600123456 ZZ", "error_unknown_region"),
    ("+++++", "error_cannot_parse"), ("1-800-FLOWERS", "error_cannot_parse"),
    ("12345 67890; DROP TABLE", "error_cannot_parse"),
])
def test_bad_input(text, error):
    assert parse_input(text).error == error


def test_invalid_but_parsable_number_is_reported_not_crashed():
    r = combine(parse_input("+34 600 11").number, None, "no_key")
    keys = [w[0] for w in r.warnings]
    assert "warning_invalid" in keys and "warning_too_short" in keys and not r.lib.valid


def number(national, region="ES"):
    return phonenumbers.parse(str(national), region)


def test_suspicious_patterns():
    keys = lambda n: [k for k, _ in check_suspicious(n)]
    assert "warning_sequential_asc" in keys(number(600123456))
    assert "warning_sequential_desc" in keys(number(698765432))
    assert "warning_many_same_digits" in keys(number(600000000))
    assert "warning_palindrome" in keys(number(612343216))
    assert ("warning_test_prefix", {"prefix": "555"}) in check_suspicious(number(5551234567, "US"))
    assert check_suspicious(number(612473958)) == []


def test_operator_names_are_compared_loosely():
    assert operators_match("Movistar", "Movistar Mobile Ltd")
    assert operators_match("Vodafone", "Vodafone Espana SA")
    assert not operators_match("Orange", "Vodafone")
    assert not operators_match("", "Orange")


def test_combine_prefers_api_operator_and_reports_disagreements():
    n = parse_input("+34 600 123 456").number                    # the library says Vodafone
    api = ApiInfo(True, True, "Orange", "mobile", "FR", "France")
    r = combine(n, api)
    assert r.operator == "Orange" and r.operator_source == "api" and r.reliability == "high" and r.is_active
    keys = [k for k, _ in r.warnings]
    assert "warning_carrier_mismatch" in keys and "warning_country_mismatch" in keys


def test_combine_without_api_uses_the_library():
    r = combine(parse_input("+34 600 123 456").number, None, "no_key")
    assert r.operator == "Vodafone" and r.operator_source == "library"
    assert r.reliability == "medium" and not r.is_active and r.line_type == ""


def test_failed_api_counts_as_no_api():
    r = combine(parse_input("+34 600 123 456").number, ApiInfo(False, error="HTTP 500"), "failed")
    assert r.reliability == "medium" and not r.is_active
    assert "warning_validity_mismatch" not in [k for k, _ in r.warnings]


def test_active_number_without_any_carrier_is_flagged():
    n = parse_input("4155552671 US").number
    r = combine(n, ApiInfo(True, True, "", "landline", "US", "United States"))
    assert "warning_active_no_carrier" in [k for k, _ in r.warnings]
