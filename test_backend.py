"""
test_backend.py
Tests the backend WITHOUT calling the real Gemini API (we fake its answers).
Run with:  python -m unittest test_backend.py -v
"""
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import ai_classifier
import database
from app import app

GOOD_ANSWER = json.dumps({
    "category": "Billing",
    "priority": "P2",
    "sentiment": "Negative",
    "assigned_team": "Billing Team",
    "suggested_reply": "Sorry about the double charge. We are refunding it now.",
})
BAD_JSON = "this is not json"
WRONG_VALUE = GOOD_ANSWER.replace('"P2"', '"P9"')  # invalid priority


class BackendTests(unittest.TestCase):

    def setUp(self):
        # Use a fresh temporary database for every test.
        self.temp_dir = tempfile.TemporaryDirectory()
        database.DB_PATH = os.path.join(self.temp_dir.name, "test.db")
        database.init_db()
        self.client = app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    # ----- AI classifier -----

    @patch.object(ai_classifier, "call_gemini", return_value=GOOD_ANSWER)
    def test_valid_output_is_parsed(self, fake_gemini):
        result = ai_classifier.classify_ticket("I was charged twice")
        self.assertEqual(result.priority, "P2")
        self.assertEqual(fake_gemini.call_count, 1)

    @patch.object(ai_classifier, "call_gemini", side_effect=[BAD_JSON, WRONG_VALUE, GOOD_ANSWER])
    def test_retry_after_malformed_output(self, fake_gemini):
        result = ai_classifier.classify_ticket("I was charged twice")
        self.assertEqual(result.category, "Billing")
        self.assertEqual(fake_gemini.call_count, 3)

    @patch.object(ai_classifier, "call_gemini", return_value=BAD_JSON)
    def test_gives_up_after_max_attempts(self, fake_gemini):
        with self.assertRaises(ValueError):
            ai_classifier.classify_ticket("I was charged twice")
        self.assertEqual(fake_gemini.call_count, ai_classifier.MAX_ATTEMPTS)

    @patch.object(ai_classifier, "call_gemini", return_value="```json\n" + GOOD_ANSWER + "\n```")
    def test_markdown_fences_are_removed(self, fake_gemini):
        self.assertEqual(ai_classifier.classify_ticket("hi").sentiment, "Negative")

    # ----- API routes -----

    @patch.object(ai_classifier, "call_gemini", return_value=GOOD_ANSWER)
    def test_classify_endpoint_saves_ticket(self, fake_gemini):
        response = self.client.post("/api/classify", json={"text": "I was charged twice"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["assigned_team"], "Billing Team")
        self.assertEqual(len(database.get_tickets()), 1)

    def test_classify_rejects_empty_text(self):
        response = self.client.post("/api/classify", json={"text": "   "})
        self.assertEqual(response.status_code, 400)

    @patch.object(ai_classifier, "call_gemini", return_value=BAD_JSON)
    def test_classify_returns_502_when_ai_fails(self, fake_gemini):
        response = self.client.post("/api/classify", json={"text": "hello"})
        self.assertEqual(response.status_code, 502)
        self.assertEqual(len(database.get_tickets()), 0)

    @patch.object(ai_classifier, "call_gemini", return_value=GOOD_ANSWER)
    def test_csv_upload(self, fake_gemini):
        csv_data = b"ticket_text\nFirst ticket\nSecond ticket\n"
        response = self.client.post(
            "/api/upload",
            data={"file": (io.BytesIO(csv_data), "tickets.csv")},
            content_type="multipart/form-data",
        )
        body = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body["processed"], 2)
        self.assertEqual(body["failed"], 0)

    def test_csv_without_ticket_text_column(self):
        response = self.client.post(
            "/api/upload",
            data={"file": (io.BytesIO(b"message\nhello\n"), "tickets.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)

    @patch.object(ai_classifier, "call_gemini", return_value=GOOD_ANSWER)
    def test_filters_and_stats(self, fake_gemini):
        self.client.post("/api/classify", json={"text": "ticket one"})
        self.client.post("/api/classify", json={"text": "ticket two"})

        self.assertEqual(len(self.client.get("/api/tickets?priority=P2").get_json()), 2)
        self.assertEqual(len(self.client.get("/api/tickets?priority=P1").get_json()), 0)
        self.assertEqual(len(self.client.get("/api/tickets?category=Billing").get_json()), 2)

        stats = self.client.get("/api/stats").get_json()
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["priority"], {"P2": 2})


if __name__ == "__main__":
    unittest.main()
