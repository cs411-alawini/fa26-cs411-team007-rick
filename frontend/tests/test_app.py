"""Small unit tests that do not need a Cloud SQL connection."""

import unittest
from unittest.mock import patch

from app import app, build_filters


class FilterTests(unittest.TestCase):
    def test_empty_filter(self):
        self.assertEqual(build_filters({}), ("", ()))

    def test_filter_values_are_bound(self):
        where, values = build_filters({"origin": "ord", "destination": "LAX", "airline": "3"})
        self.assertEqual(values, ("ORD", "LAX", 3))
        self.assertEqual(where.count("%s"), 3)
        self.assertNotIn("ORD", where)
        self.assertNotIn("LAX", where)

    def test_invalid_airport_is_rejected(self):
        with self.assertRaises(ValueError):
            build_filters({"origin": "ORD' OR 1=1"})

    def test_invalid_airline_is_rejected(self):
        with self.assertRaises(ValueError):
            build_filters({"airline": "1 OR 1=1"})


class APITests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_front_page_exists(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Flight Delay Analytics", response.data)

    def test_invalid_search_returns_400(self):
        response = self.client.get("/api/flights?origin=bad%20input")
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json)

    @patch("app.query_all")
    @patch("app.query_one")
    def test_search_returns_live_query_results(self, fake_query_one, fake_query_all):
        fake_query_one.return_value = {
            "TotalFlights": 1, "AvgArrivalDelayMinutes": 10.0,
            "OnTimeRate": 100.0, "CancellationRate": 0.0,
        }
        fake_query_all.return_value = [{"FlightID": 42, "Origin": "ORD", "Destination": "LAX"}]
        response = self.client.get("/api/flights?origin=ORD&destination=LAX")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["summary"]["TotalFlights"], 1)
        self.assertEqual(response.json["flights"][0]["Origin"], "ORD")
        self.assertEqual(fake_query_one.call_args.args[1], ("ORD", "LAX"))
        self.assertEqual(fake_query_all.call_args.args[1], ("ORD", "LAX"))


if __name__ == "__main__":
    unittest.main()
