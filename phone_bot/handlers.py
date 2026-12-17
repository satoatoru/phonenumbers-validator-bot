from __future__ import annotations

import asyncio
import logging
from typing import Optional

from telegram import InlineKeyboardButton as Button, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

from .checker import Parsed
from .config import Settings
from .render import render_error, render_history, render_result
from .service import PhoneService, RateLimiter
from .texts import LANGS, t

log = logging.getLogger(__name__)
AWAITING = "awaiting_number"
RU_LIKE = {"ru", "uk", "be"}


def menu_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [Button(t(lang, "btn_check"), callback_data="check")],
        [Button(t(lang, "btn_history"), callback_data="history")],
        [Button(t(lang, "btn_help"), callback_data="help")],
        [Button(t(lang, "btn_language"), callback_data="language")],
    ])


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[Button("🇷🇺 Русский", callback_data="setlang:ru")],
                                 [Button("🇬🇧 English", callback_data="setlang:en")]])


class Handlers:
    def __init__(self, settings: Settings, service: PhoneService) -> None:
        self.settings = settings
        self.service = service
        self.limiter = RateLimiter(settings.rate_limit_per_minute)

    # ---- helpers

    async def _lang(self, update: Update) -> str:
        user = update.effective_user
        saved = await asyncio.to_thread(self.service.storage.get_lang, user.id)
        if saved in LANGS:
            return saved
        code = (user.language_code or "en").split("-")[0].lower()
        return "ru" if code in RU_LIKE else "en"

    async def _allowed(self, update: Update) -> bool:
        ids = self.settings.allowed_user_ids
        user = update.effective_user
        if not ids or (user and user.id in ids):
            return True
        if update.callback_query:
            await update.callback_query.answer("No access", show_alert=True)
        elif update.effective_chat and update.effective_chat.type == "private":
            await update.effective_message.reply_text(t("en", "no_access", id=user.id if user else "?"))
        return False

    async def _send(self, update: Update, text: str, markup: Optional[InlineKeyboardMarkup] = None,
                    html: bool = True) -> None:
        kwargs = {"parse_mode": "HTML"} if html else {}
        if update.callback_query:
            await update.callback_query.edit_message_text(text, reply_markup=markup, **kwargs)
        else:
            await update.effective_message.reply_text(text, reply_markup=markup, **kwargs)

    # ---- commands

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not await self._allowed(update):
            return
        lang = await self._lang(update)
        context.user_data[AWAITING] = False
        await self._send(update, t(lang, "welcome"), menu_keyboard(lang))

    async def menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not await self._allowed(update):
            return
        lang = await self._lang(update)
        context.user_data[AWAITING] = False
        await self._send(update, t(lang, "menu"), menu_keyboard(lang))

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if await self._allowed(update):
            lang = await self._lang(update)
            await self._send(update, t(lang, "help"), menu_keyboard(lang))

    async def check_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not await self._allowed(update):
            return
        lang = await self._lang(update)
        if context.args:
            await self._check(update, context, " ".join(context.args), lang)
        else:
            context.user_data[AWAITING] = True
            await self._send(update, t(lang, "check_prompt"))

    async def history_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if await self._allowed(update):
            await self._history(update, await self._lang(update))

    async def forget_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if await self._allowed(update):
            await self._forget_ask(update, await self._lang(update))

    async def language_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if await self._allowed(update):
            await self._send(update, t("en", "select_language"), language_keyboard())

    # ---- shared actions

    async def _history(self, update: Update, lang: str) -> None:
        records = await asyncio.to_thread(self.service.storage.recent, update.effective_user.id,
                                          self.settings.history_size)
        await self._send(update, render_history(lang, records), menu_keyboard(lang))

    async def _forget_ask(self, update: Update, lang: str) -> None:
        await self._send(update, t(lang, "forget_ask"), InlineKeyboardMarkup([[
            Button(t(lang, "forget_yes"), callback_data="forget_yes"),
            Button(t(lang, "forget_no"), callback_data="menu")]]), html=False)

    async def _check(self, update: Update, context: ContextTypes.DEFAULT_TYPE, text: str, lang: str) -> None:
        user_id = update.effective_user.id
        context.user_data[AWAITING] = False
        if not self.limiter.allow(user_id):
            await self._send(update, t(lang, "rate_limited"), menu_keyboard(lang))
            return
        try:
            outcome = await self.service.check(user_id, text)
            if isinstance(outcome, Parsed):
                message = render_error(lang, outcome.error)
            else:
                message = render_result(lang, outcome)
        except Exception:
            log.exception("Check failed")  # the number itself is not logged
            message = t(lang, "error_occurred")
        await self._send(update, message, menu_keyboard(lang))

    # ---- text and buttons

    async def text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not await self._allowed(update):
            return
        lang = await self._lang(update)
        if not context.user_data.get(AWAITING):
            await self._send(update, t(lang, "choose_action"), menu_keyboard(lang))
            return
        await self._check(update, context, update.effective_message.text or "", lang)

    async def button(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        if not await self._allowed(update):
            return
        await query.answer()
        user_id = update.effective_user.id
        action, _, arg = (query.data or "").partition(":")

        if action == "setlang" and arg in LANGS:
            await asyncio.to_thread(self.service.storage.set_lang, user_id, arg)
            await self._send(update, t(arg, "language_changed"), menu_keyboard(arg))
            return
        lang = await self._lang(update)
        if action == "check":
            context.user_data[AWAITING] = True
            await self._send(update, t(lang, "check_prompt"))
        elif action == "history":
            await self._history(update, lang)
        elif action == "help":
            await self._send(update, t(lang, "help"), menu_keyboard(lang))
        elif action == "language":
            await self._send(update, t("en", "select_language"), language_keyboard())
        elif action == "forget_yes":
            count = await asyncio.to_thread(self.service.storage.forget, user_id)
            await self._send(update, t(lang, "forgotten", count=count), menu_keyboard(lang), html=False)
        elif action == "menu":
            context.user_data[AWAITING] = False
            await self._send(update, t(lang, "menu"), menu_keyboard(lang))
        else:
            await self._send(update, t(lang, "menu"), menu_keyboard(lang))

    async def on_error(self, update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        log.error("Unhandled error: %s", type(context.error).__name__, exc_info=context.error)


def register(application: Application, h: Handlers) -> None:
    for name, callback in (("start", h.start), ("menu", h.menu), ("check", h.check_command),
                           ("history", h.history_command), ("forget", h.forget_command),
                           ("language", h.language_command), ("help", h.help_command)):
        application.add_handler(CommandHandler(name, callback))
    application.add_handler(CallbackQueryHandler(h.button))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, h.text))
    application.add_error_handler(h.on_error)
