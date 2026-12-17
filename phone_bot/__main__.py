import logging
import sys

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application

from .config import load_settings
from .handlers import Handlers, register
from .numverify import NumVerify
from .service import PhoneService
from .storage import Storage

log = logging.getLogger("phone_bot")


def main() -> None:
    load_dotenv()
    settings = load_settings()
    outputs = [logging.StreamHandler(sys.stdout)]
    if settings.log_file:
        outputs.append(logging.FileHandler(settings.log_file, encoding="utf-8"))
    logging.basicConfig(level=logging.INFO, handlers=outputs,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # These libraries log full request URLs: the Telegram one contains the bot token.
    for noisy in ("httpx", "httpcore", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    api = NumVerify(settings.numverify_key, settings.numverify_url) if settings.numverify_key else None
    if api is None:
        log.warning("NUMVERIFY_API_KEY is not set: only the phonenumbers library is used.")
    storage = Storage(settings.db_path)
    service = PhoneService(storage, api, settings.default_region, settings.api_daily_limit)

    application = Application.builder().token(settings.bot_token).build()
    register(application, Handlers(settings, service))
    log.info("Started")
    try:
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    finally:
        storage.close()


if __name__ == "__main__":
    main()
