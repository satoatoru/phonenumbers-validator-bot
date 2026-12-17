"""Turns results into HTML messages. Everything that did not come from our own texts is escaped."""

from __future__ import annotations

from html import escape
from typing import Sequence

from .checker import CheckResult
from .storage import Record
from .texts import t


def flag(region: str) -> str:
    if len(region) != 2 or not region.isalpha():
        return "🏴"
    return "".join(chr(127397 + ord(c)) for c in region.upper())


def _or_unknown(lang: str, value: str) -> str:
    return escape(value) if value else t(lang, "unknown")


def type_label(lang: str, type_key: str) -> str:
    return t(lang, f"type_{type_key}")


def line_label(lang: str, line_type: str) -> str:
    if not line_type:
        return t(lang, "unknown")
    key = f"line_{line_type}"
    return t(lang, key) if t(lang, key) != key else escape(line_type.replace("_", " ").capitalize())


def render_error(lang: str, error_key: str) -> str:
    return t(lang, error_key)


def render_result(lang: str, r: CheckResult) -> str:
    lib, api = r.lib, r.api
    if r.api and r.api.success:
        active = t(lang, "active_yes") if r.is_active else t(lang, "active_no")
        if r.is_active and not r.operator:
            active = t(lang, "active_no_carrier")
    else:
        active = t(lang, "active_unknown")

    operator = _or_unknown(lang, r.operator)
    if r.operator_source:
        operator += f" ({t(lang, 'source_' + r.operator_source)})"
    country = (api.country_name if api and api.success and api.country_name else lib.country_name)
    location = api.location if api and api.success and api.location else lib.location
    zones = ", ".join(lib.timezones)

    rows = [
        f"{t(lang, 'number')}: {escape(lib.international)}",
        f"{t(lang, 'format')}: {t(lang, 'valid') if lib.valid else t(lang, 'invalid')}",
        f"{t(lang, 'active')}: {active}",
        f"{t(lang, 'type')}: {type_label(lang, lib.type_key)}",
        f"{t(lang, 'line')}: {line_label(lang, r.line_type)}",
        f"{t(lang, 'carrier')}: {operator}",
        f"{t(lang, 'country')}: {_or_unknown(lang, country)} {flag(lib.region)}",
        f"{t(lang, 'region')}: {_or_unknown(lang, location)}",
        f"{t(lang, 'timezone')}: {_or_unknown(lang, zones)}",
        f"{t(lang, 'reliability')}: {t(lang, 'reliability_' + r.reliability)}",
    ]
    out = [t(lang, "result_title"), "\n".join(rows), "",
           t(lang, "additional"), t(lang, "national_format", value=escape(lib.national)), f"• RFC3966: {escape(lib.rfc3966)}"]

    if r.warnings:
        out += ["", t(lang, "warnings")]
        out += [f"• {escape(t(lang, key, **params))}" for key, params in r.warnings]
    if r.api_note in ("limit", "failed"):
        out += ["", t(lang, "api_" + r.api_note)]
    if r.is_active and not r.operator:
        out += ["", t(lang, "note_active")]
    if not lib.valid:
        out += ["", t(lang, "tip")]
    if lib.type_key == "premium_rate":
        out += ["", t(lang, "premium_warning")]
    return "\n".join(out)


def render_history(lang: str, records: Sequence[Record]) -> str:
    if not records:
        return t(lang, "history_empty")
    blocks = [t(lang, "history_title")]
    for i, rec in enumerate(records, 1):
        icon = "✅" if rec.valid and rec.active else "⚠️" if rec.valid else "❌"
        blocks.append(t(lang, "history_record", icon=icon, num=i, number=escape(rec.number),
                        operator=_or_unknown(lang, rec.carrier), country=_or_unknown(lang, rec.country_name),
                        flag=flag(rec.region), date=rec.created))
    return "\n\n".join(blocks)
