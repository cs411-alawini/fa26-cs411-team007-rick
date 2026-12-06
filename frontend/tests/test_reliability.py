"""Tests for the route reliability route (mocked, no Cloud SQL needed)."""

import unittest
from unittest.mock import MagicMock, patch

from app import app


def fake_connection(airlines, causes):
    cursor = MagicMock()
    cursor.fetchall.side_effect = [airlines, causes]
    cursor.nextset.side_effect = [True, False]
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value = cursor
    return connection, cursor


class ReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    @patch("routes.reliability.get_db_connection")
    def test_calls_procedure_and_returns_both_result_sets(self, fake_get):
        airlines = [{"Airline": "Delta", "Label": "reliable"}]
        causes = [{"DelayType": "Weather", "Occurrences": 4}]
        connection, cursor = fake_connection(airlines, causes)
        fake_get.return_value = connection

        response = self.client.get("/api/route-reliability?origin=ord&dest=lga")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["airlines"], airlines)
        self.assertEqual(response.json["causes"], causes)
        sql, params = cursor.execute.call_args.args
        self.assertIn("CALL sp_route_reliability", sql)
        self.assertEqual(params, ("ORD", "LGA"))
        connection.close.assert_called_once()

    @patch("routes.reliability.get_db_connection")
    def test_not_enough_data_passes_through(self, fake_get):
        airlines = [{"Airline": "N/A", "Flights": 3, "Label": "not enough data"}]
        connection, _ = fake_connection(airlines, [])
        fake_get.return_value = connection
        response = self.client.get("/api/route-reliability?origin=CMI&dest=ORD")
        self.assertEqual(response.json["airlines"][0]["Label"], "not enough data")
        self.assertEqual(response.json["causes"], [])

    def test_invalid_codes_rejected(self):
        response = self.client.get("/api/route-reliability?origin=ORD'--&dest=LGA")
        self.assertEqual(response.status_code, 400)
        response = self.client.get("/api/route-reliability?origin=ORD")
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
