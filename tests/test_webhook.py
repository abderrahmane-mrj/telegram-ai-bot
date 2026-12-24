import http.client
import json
import os
import sys
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

os.environ["TELEGRAM_BOT_TOKEN"] = "123456:test-token"
os.environ["INCEPTION_API_KEY"] = "test-key"
os.environ["TELEGRAM_WEBHOOK_SECRET"] = "test-secret"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api import webhook  # noqa: E402

UPDATE = json.dumps({
    "update_id": 1,
    "message": {
        "message_id": 1,
        "date": 0,
        "chat": {"id": 1, "type": "private"},
        "from": {"id": 1, "is_bot": False, "first_name": "Test"},
        "text": "Hello",
    },
})


class WebhookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), webhook.handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, body, secret=None):
        headers = {"X-Telegram-Bot-Api-Secret-Token": secret} if secret else {}
        conn = http.client.HTTPConnection(*self.server.server_address)
        conn.request("POST", "/api/webhook", body, headers)
        status = conn.getresponse().status
        conn.close()
        return status

    def test_rejects_missing_or_wrong_secret(self):
        with patch.object(webhook, "ask_ai") as ask_ai:
            self.assertEqual(self.post(UPDATE), 403)
            self.assertEqual(self.post(UPDATE, "wrong"), 403)
            ask_ai.assert_not_called()

    def test_rejects_empty_body(self):
        self.assertEqual(self.post("", "test-secret"), 400)

    def test_replies_and_respects_telegram_limit(self):
        with patch.object(webhook, "ask_ai", return_value="x" * 5000), \
                patch.object(webhook.bot, "reply_to") as reply:
            self.assertEqual(self.post(UPDATE, "test-secret"), 200)
        self.assertEqual(len(reply.call_args.args[1]), 4096)

    def test_accepts_requests_when_secret_is_not_configured(self):
        with patch.object(webhook, "WEBHOOK_SECRET", ""), \
                patch.object(webhook, "ask_ai", return_value="Hi"), \
                patch.object(webhook.bot, "reply_to"):
            self.assertEqual(self.post(UPDATE), 200)


if __name__ == "__main__":
    unittest.main()
