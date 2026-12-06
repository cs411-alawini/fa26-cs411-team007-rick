
"""Tests for the admin feature."""

import os
import unittest

from unittest.mock import patch, MagicMock
from app import app
from routes.admin_flights import validate


class AdminTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

        self.env = patch.dict(
            os.environ,
            {
                "ADMIN_TOKEN": "",
                "K_SERVICE": "",
                "DB_SOCKET": ""
            }
        )

        self.env.start()
        self.addCleanup(self.env.stop)

    @patch("routes.admin_flights.query_one")
    def test_read(self, query):
        query.return_value = {
            "FlightID": 42,
            "Origin": "ORD",
            "Destination": "LAX"
        }

        response = self.client.get("/api/admin/flights/42")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["FlightID"], "42")
        self.assertEqual(query.call_args.args[1], (42,))

    @patch("routes.admin_flights.query_one", return_value=None)
    def test_missing(self, query):
        response = self.client.get("/api/admin/flights/42")

        self.assertEqual(response.status_code, 404)

    def test_invalid_route(self):
        response = self.client.get(
            "/api/route-stats?origin=ORD&destination=ORD"
        )

        self.assertEqual(response.status_code, 400)

    @patch("routes.route_stats.query_one")
    def test_route_stats(self, query):
        query.return_value = {
            "TotalFlights": 4,
            "DelayedFlights": 1,
            "CancelledFlights": 0
        }

        response = self.client.get(
            "/api/route-stats?origin=ord&destination=LAX"
        )

        self.assertEqual(response.json["TotalFlights"], 4)

        self.assertEqual(
            query.call_args.args[1],
            ("ORD", "LAX")
        )

    def test_protected_writes(self):
        with patch.dict(os.environ, {"ADMIN_TOKEN": "secret"}):
            response = self.client.post(
                "/api/admin/flights",
                json={}
            )

            self.assertEqual(response.status_code, 403)

    def test_invalid_same_airport(self):
        with self.assertRaises(ValueError):
            validate(
                {
                    "AirlineID": 1,
                    "Origin": "ORD",
                    "Destination": "ORD"
                },
                MagicMock()
            )

    @patch("routes.admin_flights.get_tx_connection")
    def test_create(self, connect):
        connection = connect.return_value

        cursor = (
            connection.cursor.return_value.__enter__.return_value
        )

        cursor.lastrowid = 42

        cursor.fetchone.side_effect = [
            {"AirlineID": 1},
            {"AirportID": 2},
            {"AirportID": 3},
            {"FlightID": 42}
        ]

        result = self.client.post(
            "/api/admin/flights",
            json={
                "AirlineID": 1,
                "Origin": "ORD",
                "Destination": "LAX",
                "FlightDate": "2026-01-31",
                "ArrivalDelayMinutes": -5
            }
        )

        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.json["FlightID"], "42")

        connection.commit.assert_called_once()

        self.assertIn(
            "INSERT INTO FLIGHT",
            cursor.execute.call_args_list[3].args[0]
        )

    @patch("routes.admin_flights.get_tx_connection")
    def test_update(self, connect):
        connection = connect.return_value

        cursor = (
            connection.cursor.return_value.__enter__.return_value
        )

        old = {
            "FlightID": 42,
            "AirlineID": 1,
            "Origin": "ORD",
            "Destination": "LAX",
            "FlightDate": "2026-01-31",
            "Cancelled": 0,
            "Diverted": 0
        }

        cursor.fetchone.side_effect = [
            {"FlightID": 42},
            old,
            {"AirlineID": 1},
            {"AirportID": 2},
            {"AirportID": 3},
            {**old, "ArrivalDelayMinutes": 30}
        ]

        result = self.client.put(
            "/api/admin/flights/42",
            json={"ArrivalDelayMinutes": 30}
        )

        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json["ArrivalDelayMinutes"], 30)

        connection.commit.assert_called_once()

    @patch("routes.admin_flights.get_tx_connection")
    def test_delete(self, connect):
        connection = connect.return_value

        cursor = (
            connection.cursor.return_value.__enter__.return_value
        )

        cursor.fetchone.side_effect = [
            {"FlightID": 42},
            {
                "FlightID": 42,
                "Origin": "ORD",
                "Destination": "LAX"
            }
        ]

        result = self.client.delete("/api/admin/flights/42")

        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json["deleted"])

        connection.commit.assert_called_once()

        self.assertEqual(
            cursor.execute.call_args.args[1],
            (42,)
        )

    @patch("routes.admin_flights.get_tx_connection")
    def test_invalid_create_rolls_back(self, connect):
        connection = connect.return_value

        result = self.client.post(
            "/api/admin/flights",
            json={}
        )

        self.assertEqual(result.status_code, 400)

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()