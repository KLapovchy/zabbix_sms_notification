# Zabbix SMS przez Twilio

[![testy](https://github.com/KLapovchy/zabbix_sms_notification/actions/workflows/testy.yml/badge.svg)](https://github.com/KLapovchy/zabbix_sms_notification/actions/workflows/testy.yml)

Skrypt w Pythonie, dzięki któremu Zabbix wysyła alerty SMS-em. Przydaje się, gdy awaria zabiera też internet albo pocztę administratora, a telefon nadal ma zasięg.

Skrypt korzysta z [Twilio](https://www.twilio.com), które pobiera opłatę za każdy SMS.

## Wymagania

- Zabbix 6.0 LTS lub nowszy
- Python 3.10 lub nowszy
- konto Twilio z numerem, z którego można wysyłać SMS-y
- dostęp serwera Zabbix do `api.twilio.com` (port 443)

## Instalacja

Na serwerze Zabbix (przykład dla Debiana i Ubuntu):

```bash
sudo git clone https://github.com/KLapovchy/zabbix_sms_notification.git /opt/zabbix-sms
cd /opt/zabbix-sms
sudo python3 -m venv venv
sudo venv/bin/pip install -r requirements.txt
```

Wpisz dane z konsoli Twilio i ogranicz dostęp do pliku, bo jest w nim token:

```bash
sudo cp config.example.json config.json
sudo nano config.json
sudo chown root:zabbix config.json
sudo chmod 640 config.json
```

| Pole | Co wpisać |
|---|---|
| `account_sid` | Account SID z konsoli Twilio |
| `auth_token` | Auth Token z konsoli Twilio |
| `from_number` | Twój numer w Twilio, np. `+48500100200` |
| `max_length` | najdłuższa wiadomość w znakach, domyślnie 300 |

Dodaj skrót w folderze, w którym Zabbix szuka skryptów (`AlertScriptsPath` w `zabbix_server.conf`):

```bash
printf '#!/bin/sh\nexec /opt/zabbix-sms/venv/bin/python /opt/zabbix-sms/sms_sender.py "$@"\n' | sudo tee /usr/lib/zabbix/alertscripts/sms_sender.sh
sudo chmod +x /usr/lib/zabbix/alertscripts/sms_sender.sh
```

Wyślij próbny SMS jako użytkownik Zabbixa:

```bash
sudo -u zabbix /usr/lib/zabbix/alertscripts/sms_sender.sh +48500100200 "Test" "Zabbix potrafi wysłać SMS"
```

## Ustawienia w Zabbixie

1. **Alerts > Media types > Create media type.** Typ: `Script`, nazwa skryptu: `sms_sender.sh`.
2. Dodaj trzy parametry w tej kolejności: `{ALERT.SENDTO}`, `{ALERT.SUBJECT}`, `{ALERT.MESSAGE}`.
3. W zakładce **Message templates** dodaj krótkie szablony dla problemu i powrotu. SMS to nie e-mail, wystarczy host, opis i godzina.
4. **Users > Users > Media:** dodaj użytkownikowi ten typ i numer w formacie `+48500100200`. Zaznacz tylko poważne alerty, na przykład *High* i *Disaster*.
5. **Alerts > Actions > Trigger actions:** wybierz wysyłkę przez nowy typ mediów.

W Zabbixie 6.0 typy mediów są w menu **Administration**, a akcje w **Configuration**.

## Gdy SMS nie przychodzi

| Komunikat | Co zrobić |
|---|---|
| Brak pliku z ustawieniami | skopiuj `config.example.json` do `config.json` |
| Użytkownik Zabbixa nie może odczytać pliku | powtórz `chown` i `chmod` z instalacji |
| Numer musi mieć format międzynarodowy | wpisz numer z `+48` na początku |
| Twilio nie przyjęło wiadomości | w komunikacie jest powód od Twilio, np. zły token albo brak środków |

Treść błędu widać w Zabbixie w **Reports > Action log**.

## Ile to kosztuje

Twilio liczy każdą część wiadomości osobno. SMS z polskimi znakami mieści 70 znaków, a w dłuższej wiadomości jedna część ma ich 67, więc limit 300 znaków to najwyżej 5 części. Ceny są w cenniku Twilio.

## Testy

```bash
python -m unittest discover -s tests
```

Testy nie wysyłają SMS-ów i nie potrzebują konta Twilio.

## In English

A Zabbix media type script that sends alerts as SMS through Twilio. Works with Zabbix 6.0 LTS and newer. Copy `config.example.json` to `config.json`, fill in your Twilio credentials and register the script with the parameters `{ALERT.SENDTO}`, `{ALERT.SUBJECT}` and `{ALERT.MESSAGE}`.

## Autor

Dawid Szempruch, [Woodland Edge](https://woodlandedge.pl). Licencja [MIT](LICENSE).
