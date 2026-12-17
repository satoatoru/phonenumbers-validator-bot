import asyncio
from datetime import datetime
from types import SimpleNamespace

import pytest

from phone_bot.config import load_settings
from phone_bot.handlers import Handlers, register
from phone_bot.numverify import ApiInfo
from phone_bot.service import PhoneService
from phone_bot.storage import Storage
from phone_bot.texts import LANGS, TEXTS, t
from phone_bot.render import render_history, render_result
from tests.test_service import FakeApi


class Chat:
    """One user's chat: records what they see, feeds updates to the handlers."""

    def __init__(self, user_id=1, language_code="en", chat_type="private"):
        self.user_id, self.language_code, self.chat_type = user_id, language_code, chat_type
        self.text, self.buttons, self.alerts, self.user_data, self.args = "", [], [], {}, []
        self.sent = []

    def _update(self, query=None, message_text=None):
        async def reply_text(text, reply_markup=None, parse_mode=None):
            self._show(text, reply_markup)
        message = SimpleNamespace(reply_text=reply_text, text=message_text)
        return SimpleNamespace(
            effective_user=SimpleNamespace(id=self.user_id, language_code=self.language_code),
            effective_chat=SimpleNamespace(type=self.chat_type), effective_message=message, callback_query=query)

    def _show(self, text, markup):
        self.text = text
        self.sent.append(text)
        self.buttons = [b.callback_data for row in (markup.inline_keyboard if markup else []) for b in row]

    @property
    def ctx(self):
        return SimpleNamespace(user_data=self.user_data, args=self.args)

    def command(self, handler, args=()):
        self.args = list(args)
        asyncio.run(handler(self._update(), self.ctx))

    def say(self, handlers, text):
        asyncio.run(handlers.text(self._update(message_text=text), self.ctx))

    def press(self, handlers, data):
        chat = self

        class Query:
            async def answer(self, text=None, show_alert=False):
                chat.alerts.append(text)

            async def edit_message_text(self, text, reply_markup=None, parse_mode=None):
                chat._show(text, reply_markup)
        Query.data = data
        asyncio.run(handlers.button(self._update(query=Query()), self.ctx))


@pytest.fixture
def world(tmp_path):
    storage = Storage(tmp_path / "h.db", now=lambda: datetime(2026, 12, 17, 12, 0))
    api = FakeApi(ApiInfo(True, True, "Orange <b>&", "mobile", "ES", "Spain"))
    settings = load_settings({"BOT_TOKEN": "1:x", "RATE_LIMIT_PER_MINUTE": "3"})
    handlers = Handlers(settings, PhoneService(storage, api, None))
    yield SimpleNamespace(h=handlers, storage=storage, api=api, settings=settings)
    storage.close()


def test_language_follows_telegram_setting_until_chosen(world):
    ru, en = Chat(1, "ru"), Chat(2, "en")
    ru.command(world.h.start); en.command(world.h.start)
    assert "Привет" in ru.text and "Hello" in en.text
    en.press(world.h, "language"); en.press(world.h, "setlang:ru")
    assert "русский" in en.text
    en.command(world.h.menu)
    assert en.text == t("ru", "menu")          # remembered across messages
    ru.command(world.h.menu)
    assert ru.text == t("ru", "menu")


def test_two_users_do_not_share_language(world):
    a, b = Chat(1, "en"), Chat(2, "en")
    a.press(world.h, "setlang:ru")
    b.command(world.h.menu)
    assert b.text == t("en", "menu")


def test_full_check_flow_with_buttons(world):
    chat = Chat()
    chat.command(world.h.start)
    chat.press(world.h, "check")
    assert "Number check" in chat.text
    chat.say(world.h, "+34 600 123 456")
    assert "Check result" in chat.text and "+34 600 12 34 56" in chat.text
    assert "Orange &lt;b&gt;&amp;" in chat.text and "<b>&" not in chat.text     # carrier name is escaped
    assert "check" in chat.buttons and "history" in chat.buttons
    chat.press(world.h, "history")
    assert "+34 600 12 34 56" in chat.text


def test_text_without_pressing_check_only_shows_the_menu(world):
    chat = Chat()
    chat.say(world.h, "+34600123456")
    assert chat.text == t("en", "choose_action") and world.api.calls == []


def test_check_command_with_argument(world):
    chat = Chat()
    chat.command(world.h.check_command, ["600123456", "ES"])
    assert "Check result" in chat.text and world.api.calls == ["+34600123456"]


def test_bad_input_gets_a_hint_in_the_users_language(world):
    chat = Chat(1, "ru")
    chat.command(world.h.check_command, ["hello", "world"])
    assert chat.text == t("ru", "error_cannot_parse")
    chat.command(world.h.check_command, ["600123456"])
    assert chat.text == t("ru", "error_need_region")


def test_rate_limit(world):
    chat = Chat()
    for _ in range(3):
        chat.command(world.h.check_command, ["+34600123456"])
    chat.command(world.h.check_command, ["+34600123456"])
    assert chat.text == t("en", "rate_limited") and len(world.api.calls) == 3


def test_forget_needs_confirmation_and_deletes(world):
    chat = Chat()
    chat.command(world.h.check_command, ["+34600123456"])
    chat.command(world.h.forget_command)
    assert "forget_yes" in chat.buttons and world.storage.recent(1, 10)   # nothing deleted yet
    chat.press(world.h, "forget_yes")
    assert world.storage.recent(1, 10) == [] and "1" in chat.text


def test_allowlist(tmp_path):
    storage = Storage(tmp_path / "a.db")
    settings = load_settings({"BOT_TOKEN": "1:x", "ALLOWED_USER_IDS": "5"})
    h = Handlers(settings, PhoneService(storage, None, None))
    stranger, member, group = Chat(9), Chat(5), Chat(9, chat_type="supergroup")
    stranger.command(h.start); member.command(h.start); group.command(h.start)
    assert "No access" in stranger.text and "9" in stranger.text
    assert "Hello" in member.text
    assert group.sent == []                                    # silent in groups
    stranger.press(h, "history")
    assert stranger.alerts[-1] == "No access"
    storage.close()


def test_unknown_button_does_not_crash(world):
    chat = Chat()
    chat.press(world.h, "nonsense:1")
    assert chat.text == t("en", "menu")


def test_callback_data_is_short(world):
    chat = Chat()
    chat.command(world.h.start); chat.command(world.h.forget_command); chat.press(world.h, "language")
    assert all(len(b.encode()) <= 64 for b in chat.buttons)


def test_every_text_exists_in_both_languages():
    assert set(TEXTS["ru"]) == set(TEXTS["en"])
    for key in TEXTS["ru"]:
        assert TEXTS["ru"][key].count("{") == TEXTS["en"][key].count("{"), key   # same placeholders


def test_every_warning_key_has_text_and_formats():
    from phone_bot.checker import combine, parse_input
    for lang in LANGS:
        for number in ("+34 600 11", "+34 600 123 456", "+1 555 123 4567"):
            r = combine(parse_input(number).number, ApiInfo(True, False, "X", "voip", "FR", "France"))
            text = render_result(lang, r)
            assert "{" not in text and "}" not in text


def test_history_render_in_both_languages():
    from phone_bot.storage import Record
    rec = Record("+34 600 12 34 56", True, True, "<i>Evil</i>", "ES", "Spain", "mobile", "2026-12-17 12:00")
    for lang in LANGS:
        text = render_history(lang, [rec, rec])
        assert "&lt;i&gt;Evil" in text and "🇪🇸" in text and "2. " in text
    assert render_history("en", []) == t("en", "history_empty")


def test_handlers_register_on_a_real_application(world):
    from telegram.ext import Application
    app = Application.builder().token("123456:TEST").build()
    register(app, world.h)
    assert sum(len(g) for g in app.handlers.values()) == 9      # 7 commands, buttons, text
