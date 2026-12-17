"""All user-facing text. Keys are the same in both languages (a test checks that)."""

LANGS = ("ru", "en")

TEXTS = {
    "ru": {
        "welcome": "👋 <b>Привет! Я проверяю телефонные номера.</b>\n\nЯ могу:\n✅ проверить номер на валидность\n"
                   "📡 определить оператора и страну\n🌍 показать часовой пояс\n📝 хранить историю проверок\n\n"
                   "Выбери действие:",
        "menu": "Выбери действие:",
        "choose_action": "Пожалуйста, выбери действие:",
        "check_prompt": "🔍 <b>Проверка номера</b>\n\nОтправь номер в одном из форматов:\n\n"
                        "<b>Международный:</b>\n• +34 600 123 456\n• +1 415 555 2671\n• 0034600123456\n\n"
                        "<b>С кодом страны в конце:</b>\n• 600123456 ES\n• 4155552671 US\n• 020 7946 0958 GB\n\n"
                        "<i>Пробелы, скобки и дефисы можно. Для отмены: /menu</i>",
        "help": "ℹ️ <b>Помощь</b>\n\nОтправь номер, и я проверю формат, страну, регион, тип линии, оператора "
                "и часовой пояс. Если подключён NumVerify, то ещё и активность номера.\n\n"
                "<b>Команды:</b>\n/menu — меню\n/check +34600123456 — проверить сразу\n/history — последние проверки\n"
                "/forget — удалить мои данные\n/language — язык\n\n"
                "<i>История хранится отдельно для каждого пользователя. Номера из неё можно удалить командой /forget.</i>",
        "history_empty": "📭 История пуста. Проверь первый номер!",
        "history_title": "<b>📋 Последние проверки:</b>",
        "history_record": "{icon} <b>{num}. {number}</b>\n   └ 📞 {operator} | 🌍 {country} {flag}\n   └ 📅 {date}",
        "checking": "🔍 <i>Проверяю номер...</i>",
        "error_occurred": "❌ Не получилось проверить номер. Попробуй ещё раз или используй другой формат.",
        "select_language": "🌐 <b>Выбери язык / Select language:</b>",
        "language_changed": "🌐 Язык изменён на русский",
        "forget_ask": "Удалить всю историю проверок и настройки языка? Это нельзя отменить.",
        "forget_yes": "Да, удалить",
        "forget_no": "Отмена",
        "forgotten": "🗑 Удалено записей: {count}",
        "rate_limited": "⏳ Слишком часто. Подожди минуту и попробуй снова.",
        "no_access": "Нет доступа. Твой id: {id}",
        "unknown_command_hint": "Нажми кнопку «Проверить номер» или отправь /check +34600123456",
        # errors
        "error_input_too_short": "❌ Слишком короткий ввод. Нужно минимум 5 символов.",
        "error_cannot_parse": "❌ Не удалось распознать номер. Проверь ввод: допустимы цифры, пробелы, скобки, дефисы и «+».",
        "error_need_region": "❌ Не понятно, из какой страны номер. Начни с «+» и кода страны или добавь код в конце: 600123456 ES",
        "error_unknown_region": "❌ Неизвестный код страны. Нужны две буквы: ES, US, GB, UA...",
        # result
        "result_title": "📱 <b>Результат проверки</b>",
        "number": "📟 Номер", "format": "📍 Формат", "active": "📶 Активен", "type": "📞 Тип номера",
        "line": "🔌 Тип линии", "carrier": "🏢 Оператор", "country": "🌍 Страна", "region": "🗺 Регион",
        "timezone": "⏰ Часовой пояс", "reliability": "🔒 Надёжность",
        "valid": "✅ Корректный", "invalid": "❌ Некорректный",
        "active_yes": "✅ Да", "active_no": "❌ Нет", "active_unknown": "— нет данных (NumVerify не использован)",
        "active_no_carrier": "⚠️ Существует, оператор не определён",
        "unknown": "неизвестно",
        "source_api": "NumVerify", "source_library": "библиотека",
        "reliability_high": "Высокая", "reliability_medium": "Средняя (только данные библиотеки)",
        "additional": "📊 <b>Дополнительно:</b>", "national_format": "• Национальный формат: {value}",
        "warnings": "⚠️ <b>Предупреждения:</b>", "tip": "💡 Проверь, нет ли опечатки в номере.",
        "premium_warning": "💰 Это премиум-номер: звонки на него могут быть дорогими.",
        "note_active": "💡 Номер существует в сети, но оператор не определён. Это может быть служебный номер, "
                       "небольшой региональный оператор или виртуальный номер (VoIP).",
        "api_limit": "ℹ️ Дневной лимит запросов к NumVerify исчерпан, показаны данные библиотеки.",
        "api_failed": "ℹ️ NumVerify сейчас недоступен, показаны данные библиотеки.",
        # number types
        "type_fixed_line": "Стационарный", "type_mobile": "Мобильный", "type_fixed_line_or_mobile": "Стац./моб.",
        "type_toll_free": "Бесплатный", "type_premium_rate": "Премиум", "type_shared_cost": "С разделённой оплатой",
        "type_voip": "VoIP", "type_personal_number": "Персональный", "type_pager": "Пейджер",
        "type_uan": "Универсальный", "type_voicemail": "Голосовая почта", "type_unknown": "Неизвестно",
        "line_mobile": "Мобильный", "line_landline": "Стационарный", "line_voip": "VoIP",
        # warnings
        "warning_too_short": "Слишком короткий номер",
        "warning_test_prefix": "Начинается с «тестового» префикса {prefix}",
        "warning_many_same_digits": "Слишком много одинаковых цифр",
        "warning_sequential_asc": "Есть подряд идущие цифры по возрастанию",
        "warning_sequential_desc": "Есть подряд идущие цифры по убыванию",
        "warning_palindrome": "Номер — палиндром",
        "warning_impossible": "Номер невозможен для этой страны",
        "warning_invalid": "Номер не проходит проверку валидности",
        "warning_country_mismatch": "Страна расходится: библиотека={lib}, NumVerify={api}",
        "warning_carrier_mismatch": "Операторы расходятся: библиотека={lib}, NumVerify={api}",
        "warning_validity_mismatch": "Библиотека и NumVerify по-разному оценили валидность",
        "warning_active_no_carrier": "Номер существует, но оператор не определён",
        # buttons
        "btn_check": "✅ Проверить номер", "btn_history": "📜 История", "btn_help": "ℹ️ Помощь",
        "btn_language": "🌐 Язык",
    },
    "en": {
        "welcome": "👋 <b>Hello! I validate phone numbers.</b>\n\nI can:\n✅ check that a number is valid\n"
                   "📡 identify the carrier and the country\n🌍 show the time zone\n📝 keep a history of checks\n\n"
                   "Choose an action:",
        "menu": "Choose an action:",
        "choose_action": "Please choose an action:",
        "check_prompt": "🔍 <b>Number check</b>\n\nSend a number in one of these formats:\n\n"
                        "<b>International:</b>\n• +34 600 123 456\n• +1 415 555 2671\n• 0034600123456\n\n"
                        "<b>With the country code at the end:</b>\n• 600123456 ES\n• 4155552671 US\n• 020 7946 0958 GB\n\n"
                        "<i>Spaces, brackets and hyphens are fine. To cancel: /menu</i>",
        "help": "ℹ️ <b>Help</b>\n\nSend a number and I will check the format, country, region, line type, carrier "
                "and time zone. With NumVerify enabled I also tell whether the number is active.\n\n"
                "<b>Commands:</b>\n/menu — menu\n/check +34600123456 — check right away\n/history — recent checks\n"
                "/forget — delete my data\n/language — language\n\n"
                "<i>History is kept separately for each user. Delete it with /forget.</i>",
        "history_empty": "📭 History is empty. Check your first number!",
        "history_title": "<b>📋 Recent checks:</b>",
        "history_record": "{icon} <b>{num}. {number}</b>\n   └ 📞 {operator} | 🌍 {country} {flag}\n   └ 📅 {date}",
        "checking": "🔍 <i>Checking the number...</i>",
        "error_occurred": "❌ Could not check the number. Try again or use another format.",
        "select_language": "🌐 <b>Выбери язык / Select language:</b>",
        "language_changed": "🌐 Language changed to English",
        "forget_ask": "Delete all your check history and language setting? This cannot be undone.",
        "forget_yes": "Yes, delete",
        "forget_no": "Cancel",
        "forgotten": "🗑 Records deleted: {count}",
        "rate_limited": "⏳ Too many requests. Wait a minute and try again.",
        "no_access": "No access. Your id: {id}",
        "unknown_command_hint": "Press “Check a number” or send /check +34600123456",
        "error_input_too_short": "❌ Input too short. At least 5 characters are needed.",
        "error_cannot_parse": "❌ Could not recognise the number. Use digits, spaces, brackets, hyphens and “+”.",
        "error_need_region": "❌ I cannot tell which country the number is from. Start with “+” and the country code, or add a country at the end: 600123456 ES",
        "error_unknown_region": "❌ Unknown country code. Use two letters: ES, US, GB, UA...",
        "result_title": "📱 <b>Check result</b>",
        "number": "📟 Number", "format": "📍 Format", "active": "📶 Active", "type": "📞 Number type",
        "line": "🔌 Line type", "carrier": "🏢 Carrier", "country": "🌍 Country", "region": "🗺 Region",
        "timezone": "⏰ Time zone", "reliability": "🔒 Reliability",
        "valid": "✅ Valid", "invalid": "❌ Invalid",
        "active_yes": "✅ Yes", "active_no": "❌ No", "active_unknown": "— no data (NumVerify not used)",
        "active_no_carrier": "⚠️ Exists, carrier not identified",
        "unknown": "unknown",
        "source_api": "NumVerify", "source_library": "library",
        "reliability_high": "High", "reliability_medium": "Medium (library data only)",
        "additional": "📊 <b>Additional:</b>", "national_format": "• National format: {value}",
        "warnings": "⚠️ <b>Warnings:</b>", "tip": "💡 Check the number for typos.",
        "premium_warning": "💰 This is a premium-rate number: calls to it can be expensive.",
        "note_active": "💡 The number exists in the network but the carrier is not identified. It may be an "
                       "institutional number, a small regional carrier or a virtual (VoIP) number.",
        "api_limit": "ℹ️ The daily NumVerify limit is used up, showing library data.",
        "api_failed": "ℹ️ NumVerify is unavailable right now, showing library data.",
        "type_fixed_line": "Fixed line", "type_mobile": "Mobile", "type_fixed_line_or_mobile": "Fixed or mobile",
        "type_toll_free": "Toll-free", "type_premium_rate": "Premium rate", "type_shared_cost": "Shared cost",
        "type_voip": "VoIP", "type_personal_number": "Personal number", "type_pager": "Pager",
        "type_uan": "UAN", "type_voicemail": "Voicemail", "type_unknown": "Unknown",
        "line_mobile": "Mobile", "line_landline": "Landline", "line_voip": "VoIP",
        "warning_too_short": "The number is very short",
        "warning_test_prefix": "Starts with a “test-like” prefix {prefix}",
        "warning_many_same_digits": "Too many identical digits",
        "warning_sequential_asc": "Contains digits in ascending order",
        "warning_sequential_desc": "Contains digits in descending order",
        "warning_palindrome": "The number is a palindrome",
        "warning_impossible": "The number is impossible for this country",
        "warning_invalid": "The number fails validation",
        "warning_country_mismatch": "Country mismatch: library={lib}, NumVerify={api}",
        "warning_carrier_mismatch": "Carrier mismatch: library={lib}, NumVerify={api}",
        "warning_validity_mismatch": "The library and NumVerify disagree about validity",
        "warning_active_no_carrier": "The number exists but the carrier is not identified",
        "btn_check": "✅ Check a number", "btn_history": "📜 History", "btn_help": "ℹ️ Help",
        "btn_language": "🌐 Language",
    },
}


def t(lang: str, key: str, **params) -> str:
    table = TEXTS.get(lang) or TEXTS["en"]
    text = table.get(key) or TEXTS["en"].get(key) or key
    return text.format(**params) if params else text
