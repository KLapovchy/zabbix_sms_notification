"""Testy bez łączenia się z Twilio: zapytanie HTTP przechwytuje podstawiony klient."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from urllib.parse import unquote

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import sms_sender  # noqa: E402

CONFIG = {"account_sid": "AC_test", "auth_token": "tajny-token", "from_number": "+48500100200"}


class ConfigTest(unittest.TestCase):
    def write(self, text):
        file = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        self.addCleanup(os.unlink, file.name)
        with file:
            file.write(text)
        return file.name

    def test_reads_config(self):
        self.assertEqual(sms_sender.load_config(self.write(json.dumps(CONFIG))), CONFIG)

    def test_reports_missing_file_bad_json_and_missing_keys(self):
        with self.assertRaisesRegex(sms_sender.SmsError, "Brak pliku"):
            sms_sender.load_config("/nie/ma/takiego/pliku.json")
        with self.assertRaisesRegex(sms_sender.SmsError, "wiersz 2"):
            sms_sender.load_config(self.write("{\n zle"))
        with self.assertRaisesRegex(sms_sender.SmsError, "auth_token, from_number"):
            sms_sender.load_config(self.write('{"account_sid": "AC"}'))


class MessageTest(unittest.TestCase):
    def test_number_format(self):
        self.assertEqual(sms_sender.normalize_number("+48 500-100-200"), "+48500100200")
        for wrong in ("500100200", "0048500100200", "+48", "abc", ""):
            with self.assertRaises(sms_sender.SmsError):
                sms_sender.normalize_number(wrong)

    def test_joins_and_shortens(self):
        self.assertEqual(sms_sender.build_body("Awaria", "Serwer nie odpowiada"), "Awaria\nSerwer nie odpowiada")
        self.assertEqual(sms_sender.build_body("Awaria", "  "), "Awaria")
        long = sms_sender.build_body("Awaria", "x" * 1000, 160)
        self.assertEqual(len(long), 160)
        self.assertTrue(long.endswith("…"))

    def test_empty_message_is_an_error(self):
        with self.assertRaises(sms_sender.SmsError):
            sms_sender.build_body("", "  ")


class SendTest(unittest.TestCase):
    def run_main(self, status, payload):
        """Uruchamia cały skrypt, a zamiast sieci podstawia odpowiedź Twilio."""
        response = mock.Mock(status_code=status, text=json.dumps(payload), headers={})
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sms_sender, "load_config", return_value=dict(CONFIG)), mock.patch(
            "requests.Session.send", return_value=response
        ) as send, contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = sms_sender.main(["sms_sender.py", "+48600700800", "Awaria", "Zażółć"])
        return code, send, out.getvalue(), err.getvalue()

    def test_sends_message(self):
        code, send, out, _ = self.run_main(201, {"sid": "SM123"})
        request = send.call_args[0][0]
        self.assertEqual(code, 0)
        self.assertIn("SM123", out)
        self.assertEqual(request.method, "POST")
        self.assertTrue(request.url.endswith("/Accounts/AC_test/Messages.json"))
        self.assertIn("To=+48600700800", unquote(request.body))
        self.assertIn("Zażółć", unquote(request.body))

    def test_error_goes_to_stderr_without_token(self):
        code, _, out, err = self.run_main(401, {"code": 20003, "message": "Authenticate", "status": 401})
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("Authenticate", err)
        self.assertNotIn("tajny-token", err)

    def test_wrong_usage(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(sms_sender.main(["sms_sender.py", "+48600700800"]), 2)


if __name__ == "__main__":
    unittest.main()
