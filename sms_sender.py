#!/usr/bin/env python3
"""Wysyła powiadomienie z Zabbixa SMS-em przez Twilio.

Użycie: sms_sender.py <numer> <temat> <treść>

Zabbix uruchamia ten skrypt jako typ mediów „Script”. Kod wyjścia 0 oznacza,
że Twilio przyjęło wiadomość. Przy błędzie opis trafia na stderr, skąd Zabbix
pokazuje go przy nieudanym powiadomieniu.
"""

import json
import os
import re
import sys

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
REQUIRED = ("account_sid", "auth_token", "from_number")
# Wiadomość z polskimi znakami mieści 70 znaków w jednym SMS-ie (67 w dłuższej, łączonej).
# Limit pilnuje, żeby jeden rozgadany alert nie wysłał kilkunastu płatnych SMS-ów.
DEFAULT_MAX_LENGTH = 300
TIMEOUT_S = 15


class SmsError(Exception):
    """Błąd z opisem, który można pokazać administratorowi."""


def load_config(path=CONFIG_FILE):
    try:
        with open(path, encoding="utf-8") as file:
            config = json.load(file)
    except FileNotFoundError:
        raise SmsError(f"Brak pliku z ustawieniami: {path}. Skopiuj config.example.json.") from None
    except PermissionError:
        raise SmsError(f"Użytkownik Zabbixa nie może odczytać pliku {path}.") from None
    except json.JSONDecodeError as error:
        raise SmsError(f"Plik {path} nie jest poprawnym JSON-em (wiersz {error.lineno}).") from None
    missing = [key for key in REQUIRED if not config.get(key)]
    if missing:
        raise SmsError(f"W pliku {path} brakuje: {', '.join(missing)}.")
    return config


def normalize_number(number):
    """Numer w formacie międzynarodowym, np. +48500100200. Spacje i myślniki są pomijane."""
    cleaned = re.sub(r"[\s\-()]", "", number)
    if not re.fullmatch(r"\+[1-9]\d{6,14}", cleaned):
        raise SmsError(f"Numer „{number}” musi mieć format międzynarodowy, np. +48500100200.")
    return cleaned


def build_body(subject, message, max_length=DEFAULT_MAX_LENGTH):
    """Temat i treść jako jeden SMS, skrócony do limitu."""
    body = "\n".join(part for part in (subject.strip(), message.strip()) if part)
    if not body:
        raise SmsError("Wiadomość jest pusta.")
    if len(body) > max_length:
        body = body[: max_length - 1].rstrip() + "…"
    return body


def send_sms(to_number, body, config):
    try:
        from twilio.base.exceptions import TwilioException
        from twilio.http.http_client import TwilioHttpClient
        from twilio.rest import Client
    except ImportError:
        raise SmsError("Brak biblioteki twilio. Uruchom: pip install -r requirements.txt") from None

    try:
        client = Client(
            config["account_sid"],
            config["auth_token"],
            http_client=TwilioHttpClient(timeout=TIMEOUT_S),
        )
        return client.messages.create(body=body, from_=config["from_number"], to=to_number).sid
    except (TwilioException, OSError) as error:
        raise SmsError(f"Twilio nie przyjęło wiadomości: {error}") from error


def main(argv):
    if len(argv) != 4:
        print("Użycie: sms_sender.py <numer> <temat> <treść>", file=sys.stderr)
        return 2
    try:
        config = load_config()
        number = normalize_number(argv[1])
        body = build_body(argv[2], argv[3], int(config.get("max_length", DEFAULT_MAX_LENGTH)))
        sid = send_sms(number, body, config)
    except SmsError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Wysłano SMS do {number}, identyfikator {sid}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
