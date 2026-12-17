"""Parsing and checking with the `phonenumbers` library. No Telegram, no network, no language:
results carry keys and parameters, and the text is produced later in the user's language."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

import phonenumbers
from phonenumbers import PhoneNumberType as T, carrier, geocoder, timezone

TYPE_KEYS = {
    T.FIXED_LINE: "fixed_line", T.MOBILE: "mobile", T.FIXED_LINE_OR_MOBILE: "fixed_line_or_mobile",
    T.TOLL_FREE: "toll_free", T.PREMIUM_RATE: "premium_rate", T.SHARED_COST: "shared_cost",
    T.VOIP: "voip", T.PERSONAL_NUMBER: "personal_number", T.PAGER: "pager", T.UAN: "uan",
    T.VOICEMAIL: "voicemail", T.UNKNOWN: "unknown",
}
ALLOWED_CHARS = re.compile(r"^[\d\s\-\+\(\)\.]+$")
TEST_PREFIXES = ("000", "111", "123", "222", "333", "444", "555", "666", "777", "888", "999")

Warning = tuple[str, dict]  # (text key, parameters)


@dataclass(frozen=True)
class Parsed:
    number: Optional[phonenumbers.PhoneNumber] = None
    error: Optional[str] = None  # a text key


@dataclass(frozen=True)
class LibInfo:
    valid: bool
    possible: bool
    type_key: str
    region: str
    country_name: str
    international: str
    national: str
    e164: str
    rfc3966: str
    location: str
    timezones: tuple[str, ...]
    carrier: str


def parse_input(text: str, default_region: Optional[str] = None) -> Parsed:
    """Accepts '+34 600 123 456', '0034600123456', '600123456 ES', '(415) 555-2671' (with a default region)."""
    text = " ".join((text or "").split())
    if len(text) < 5:
        return Parsed(error="error_input_too_short")

    region = default_region
    parts = text.split(" ")
    if len(parts) > 1 and len(parts[-1]) == 2 and parts[-1].isalpha():
        region = parts[-1].upper()
        if region not in phonenumbers.SUPPORTED_REGIONS:
            return Parsed(error="error_unknown_region")
        text = " ".join(parts[:-1])

    if not ALLOWED_CHARS.match(text):
        return Parsed(error="error_cannot_parse")
    if text.startswith("00"):
        text = "+" + text[2:]
    try:
        number = phonenumbers.parse(text, None if text.startswith("+") else region)
    except phonenumbers.NumberParseException as exc:
        needs_region = exc.error_type == phonenumbers.NumberParseException.INVALID_COUNTRY_CODE and not text.startswith("+")
        return Parsed(error="error_need_region" if needs_region else "error_cannot_parse")
    return Parsed(number=number)


def check_suspicious(number: phonenumbers.PhoneNumber) -> list[Warning]:
    digits = str(number.national_number)
    found: list[Warning] = []
    if len(digits) < 7:
        found.append(("warning_too_short", {}))
    for prefix in TEST_PREFIXES:
        if digits.startswith(prefix):
            found.append(("warning_test_prefix", {"prefix": prefix}))
            break
    if len(set(digits)) < 3:
        found.append(("warning_many_same_digits", {}))
    pairs = [int(b) - int(a) for a, b in zip(digits, digits[1:])]
    for step, key in ((1, "warning_sequential_asc"), (-1, "warning_sequential_desc")):
        if any(pairs[i:i + 3] == [step] * 3 for i in range(len(pairs) - 2)):  # four digits in a row
            found.append((key, {}))
    if len(digits) >= 6 and digits == digits[::-1]:
        found.append(("warning_palindrome", {}))
    return found


def lib_info(number: phonenumbers.PhoneNumber) -> LibInfo:
    fmt = phonenumbers.PhoneNumberFormat
    return LibInfo(
        valid=phonenumbers.is_valid_number(number),
        possible=phonenumbers.is_possible_number(number),
        type_key=TYPE_KEYS.get(phonenumbers.number_type(number), "unknown"),
        region=phonenumbers.region_code_for_number(number) or "",
        country_name=geocoder.country_name_for_number(number, "en") or "",
        international=phonenumbers.format_number(number, fmt.INTERNATIONAL),
        national=phonenumbers.format_number(number, fmt.NATIONAL),
        e164=phonenumbers.format_number(number, fmt.E164),
        rfc3966=phonenumbers.format_number(number, fmt.RFC3966),
        location=geocoder.description_for_number(number, "en") or "",
        timezones=tuple(z for z in timezone.time_zones_for_number(number) if z != "Etc/Unknown"),
        carrier=carrier.name_for_number(number, "en") or "",
    )


_NOISE = {"llc", "ltd", "inc", "corp", "corporation", "plc", "sa", "gmbh", "llp", "co", "company", "telecom",
          "communications", "mobile", "network", "wireless", "cellular", "telephone", "telephony", "group",
          "holding", "limited", "incorporated"}


def _core(name: str) -> str:
    words = (re.sub(r"[^a-z0-9]", "", w) for w in (name or "").lower().split())
    return " ".join(w for w in words if w and w not in _NOISE)


def operators_match(a: str, b: str) -> bool:
    """Loose comparison of two carrier names ('Movistar' vs 'Telefonica Moviles Espana SA')."""
    a, b = _core(a), _core(b)
    if not a or not b:
        return False
    if a == b or a in b or b in a:
        return True
    if min(len(a), len(b)) <= 3:
        return False
    return len(set(a) & set(b)) / max(len(a), len(b)) > 0.6


@dataclass
class CheckResult:
    number: phonenumbers.PhoneNumber
    lib: LibInfo
    api: Optional["ApiInfo"]
    warnings: list[Warning] = field(default_factory=list)
    operator: str = ""
    operator_source: str = ""      # "api" | "library" | ""
    reliability: str = "medium"    # high | medium
    api_note: str = ""             # why the API was not used: "no_key" | "failed" | "limit" | ""

    @property
    def is_active(self) -> bool:
        return bool(self.api and self.api.success and self.api.valid)

    @property
    def line_type(self) -> str:
        return self.api.line_type if self.api and self.api.success else ""


from .numverify import ApiInfo  # noqa: E402  (after CheckResult: avoids a circular import)


def combine(number: phonenumbers.PhoneNumber, api: Optional[ApiInfo], api_note: str = "") -> CheckResult:
    lib = lib_info(number)
    warnings = check_suspicious(number)
    if not lib.possible:
        warnings.append(("warning_impossible", {}))
    if not lib.valid:
        warnings.append(("warning_invalid", {}))

    result = CheckResult(number, lib, api, warnings, api_note=api_note)
    api_ok = bool(api and api.success)
    result.reliability = "high" if api_ok else "medium"

    if api_ok and api.carrier:
        result.operator, result.operator_source = api.carrier, "api"
    elif lib.carrier:
        result.operator, result.operator_source = lib.carrier, "library"

    if api_ok:
        if api.country_code and lib.region and api.country_code != lib.region:
            warnings.append(("warning_country_mismatch", {"lib": lib.region, "api": api.country_code}))
        if api.carrier and lib.carrier and not operators_match(lib.carrier, api.carrier):
            warnings.append(("warning_carrier_mismatch", {"lib": lib.carrier, "api": api.carrier}))
        if api.valid != lib.valid:
            warnings.append(("warning_validity_mismatch", {}))
        if api.valid and not result.operator:
            warnings.append(("warning_active_no_carrier", {}))
    return result
