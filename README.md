# Phone Number Validator Bot

A Telegram bot that checks phone numbers. Send a number in almost any format and it tells you whether the number is valid, which country and region it belongs to, the line type (mobile, landline, VoIP, premium...), the carrier and the time zone. With an optional [NumVerify](https://apilayer.com/marketplace/number_verification-api) key it also asks whether the number is active and cross-checks the two sources, warning you when they disagree.

The interface is in Russian and English; the language is picked from the Telegram setting and can be changed in the bot.

## What it does

- Accepts `+34 600 123 456`, `0034600123456`, `600123456 ES`, `020 7946 0958 GB`, and (with `DEFAULT_REGION` set) local numbers like `(415) 555-2671`
- Validity, possibility, type, country, region, time zone and carrier from Google's `libphonenumber` data (through the `phonenumbers` package)
- Optional NumVerify lookup: active or not, line type, carrier. If it fails or is switched off, the answer is built from the library alone and says so
- Warnings for numbers that look made up: test-like prefixes, many identical digits, runs like 1234 / 9876, palindromes
- Per-user history, and `/forget` deletes everything stored about the user
- Per-user rate limit and an optional daily cap on NumVerify calls (free plans have a small quota)
- Optional allowlist of Telegram ids

## Run

Python 3.10 or newer.

```bash
pip install -r requirements.txt
cp .env.example .env     # BOT_TOKEN is the only required value
python -m phone_bot
```

Docker: see the `Dockerfile` (history is kept in the `/data` volume).

## Configuration

All settings are environment variables, described in `.env.example`: `BOT_TOKEN`, `NUMVERIFY_API_KEY`, `NUMVERIFY_URL`, `DEFAULT_REGION`, `ALLOWED_USER_IDS`, `RATE_LIMIT_PER_MINUTE`, `API_DAILY_LIMIT`, `HISTORY_SIZE`, `DB_PATH`, `LOG_FILE`.

NumVerify note: the default URL uses HTTPS so the key is not sent in clear text. If your NumVerify plan only supports plain HTTP, set `NUMVERIFY_URL` explicitly; I could not check which plans allow what, so look at your plan's documentation.

## Privacy

The bot stores the numbers a user checked (and the language) in a local SQLite file, only to show that user their own history. `/forget` removes it. The number itself is never written to the log, and the log silences the libraries that print request URLs (they contain the bot token and, for NumVerify, the API key).

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

57 tests, no network: input parsing in many formats, the warning heuristics, the NumVerify client against a fake session (success, error payloads, HTTP errors, timeouts, no key in error text), the combination of the two sources, the rate limiter and daily cap, the database, and the whole chat flow through the handlers in both languages, including HTML escaping of carrier names.

Not verified: the real NumVerify service (no key was used) and a run against the real Telegram API.

## Layout

```
phone_bot/
  config.py     environment settings
  checker.py    parsing, warnings, merging library and API data (no Telegram, no network)
  numverify.py  API client
  service.py    async orchestration, rate limit, daily cap
  storage.py    SQLite: history and language
  texts.py      all texts, Russian and English
  render.py     result and history messages (HTML, escaped)
  handlers.py   commands and buttons
tests/
```
