"""Airport map tests without a database connection."""

from decimal import Decimal
import os
import unittest
from unittest.mock import patch

from app import app
from routes.map_data import reliability_score


class ReliabilityScoreTests(unittest.TestCase):
    def test_weights_and_weather_sample_threshold(self):
        self.assertEqual(reliability_score(80, 10, 30, 50, 20), 75)
        self.assertEqual(reliability_score(80, 10, 30, 50, 19), 77.8)

    def test_score_bounds(self):
        self.assertEqual(reliability_score(100, 0, -10, 0, 40), 100)
        self.assertEqual(reliability_score(0, 100, 90, 100, 40), 0)
        self.assertIsNone(reliability_score(None, 10, 30, 50, 40))


class AirportMapTests(unittest.TestCase):
    @patch.dict(os.environ, {"MAP_SAMPLE_DATA": "1"})
    @patch("routes.map_data.query_all")
    def test_sample_mode_skips_database_and_labels_data(self, query):
        response = app.test_client().get("/api/map/airports")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["X-Map-Sample-Data"], "1")
        self.assertEqual(len(response.json), 4)
        query.assert_not_called()

    @patch.dict(os.environ, {"MAP_SAMPLE_DATA": "0"})
    @patch("routes.map_data.MAP_STATS_SQL", "airport stats query")
    @patch("routes.map_data.query_all")
    def test_query_results_return_numeric_markers(self, query):
        row = dict(
            code="ORD", name="Chicago O’Hare", lat=Decimal("41.97"), lon=Decimal("-87.91"),
            flights=100, on_time=Decimal("80"), cancel_rate=Decimal("10"),
            avg_delay=Decimal("30"), bad_weather_rate=None, bad_weather_flights=None,
        )
        query.return_value = [row, dict(row, code="XXX", lat=None)]
        response = app.test_client().get("/api/map/airports")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 1)
        self.assertEqual(response.json[0]["lat"], 41.97)
        self.assertEqual(response.json[0]["score"], 77.8)
        self.assertFalse(response.json[0]["weather_in_score"])
        self.assertNotIn("X-Map-Sample-Data", response.headers)
        query.assert_called_once_with("airport stats query")

    @patch.dict(os.environ, {"MAP_SAMPLE_DATA": "0"})
    @patch("routes.map_data.MAP_STATS_SQL", "")
    def test_missing_query_returns_setup_error(self):
        response = app.test_client().get("/api/map/airports")
        self.assertEqual(response.status_code, 503)
        self.assertIn("not been configured", response.json["error"])
