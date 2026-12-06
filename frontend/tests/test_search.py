"""Tests for the keyword search route (mocked, no Cloud SQL needed)."""

import unittest
from unittest.mock import patch

from app import app


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    @patch("routes.search.query_all")
    def test_search_binds_like_pattern(self, fake_query_all):
        fake_query_all.return_value = [{"Type": "airport", "Code": "ORD", "Name": "O'Hare", "City": "Chicago", "Flights": 9000}]
        response = self.client.get("/api/search?q=chi")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json[0]["Code"], "ORD")
        sql, params = fake_query_all.call_args.args
        self.assertIn("UNION", sql)
        self.assertEqual(params, ("%chi%",) * 5)
        self.assertNotIn("chi", sql)

    @patch("routes.search.query_all")
    def test_empty_query_skips_database(self, fake_query_all):
        self.assertEqual(self.client.get("/api/search?q=").json, [])
        fake_query_all.assert_not_called()

    def test_overlong_query_rejected(self):
        response = self.client.get("/api/search?q=" + "a" * 101)
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
