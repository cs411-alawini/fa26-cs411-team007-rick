"""Tests for the weather impact routes (no Cloud SQL needed)."""

import unittest
from unittest.mock import MagicMock, patch

import pymysql

from app import app


def fake_connection(cursor):
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value = cursor
    return connection


class WeatherTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    @patch("routes.weather.get_tx_connection")
    def test_refresh_commits_on_success(self, fake_get):
        cursor = MagicMock()
        cursor.rowcount = 19
        connection = fake_connection(cursor)
        fake_get.return_value = connection

        response = self.client.post("/api/weather-impact/refresh")

        self.assertEqual(response.status_code, 200)
        connection.begin.assert_called_once()
        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        first_sql = cursor.execute.call_args_list[0].args[0]
        self.assertIn("REPEATABLE READ", first_sql)

    @patch("routes.weather.get_tx_connection")
    def test_refresh_rolls_back_on_failure(self, fake_get):
        cursor = MagicMock()
        cursor.execute.side_effect = [None, None, pymysql.err.OperationalError("boom")]
        connection = fake_connection(cursor)
        fake_get.return_value = connection

        response = self.client.post("/api/weather-impact/refresh")

        self.assertEqual(response.status_code, 503)
        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()

    @patch("routes.weather.query_all")
    def test_get_returns_rows(self, fake_query_all):
        fake_query_all.return_value = [{"AirportCode": "ORD", "AboveAvgDelay": 1}]
        response = self.client.get("/api/weather-impact")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json[0]["AirportCode"], "ORD")


if __name__ == "__main__":
    unittest.main()
