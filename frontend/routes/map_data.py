"""Airport map data and historical reliability scoring."""

import os

from flask import Blueprint, jsonify

from db import query_all

bp = Blueprint("map_data", __name__)

MAP_STATS_SQL = """
WITH flight_stats AS (
    SELECT OriginAirportID,
           COUNT(*) AS flights,
           ROUND(100.0 * SUM(CASE WHEN Cancelled = 0 AND ArrivalDelayMinutes < 15
                                  THEN 1 ELSE 0 END)
                 / NULLIF(COUNT(CASE WHEN Cancelled = 0 THEN ArrivalDelayMinutes END), 0), 2) AS on_time,
           ROUND(100.0 * SUM(CASE WHEN Cancelled = 1 THEN 1 ELSE 0 END)
                 / COUNT(*), 2) AS cancel_rate,
           ROUND(AVG(CASE WHEN Cancelled = 0 THEN ArrivalDelayMinutes END), 2) AS avg_delay
    FROM FLIGHT
    GROUP BY OriginAirportID
),
primary_stations AS (
    SELECT AirportID, MIN(StationID) AS StationID
    FROM AIRPORT_WEATHER_STATION
    WHERE IsPrimary = 1
    GROUP BY AirportID
),
weather_windows AS (
    SELECT station.AirportID,
           weather.ObservationTime,
           LEAD(weather.ObservationTime) OVER (
               PARTITION BY station.AirportID ORDER BY weather.ObservationTime
           ) AS next_observation,
           TO_DAYS(weather.ObservationTime) * 24 + HOUR(weather.ObservationTime) AS observation_hour,
           weather.WindSpeed,
           weather.Visibility
    FROM primary_stations AS station
    JOIN WEATHER_OBSERVATION AS weather ON weather.StationID = station.StationID
),
bad_weather_windows AS (
    SELECT AirportID, ObservationTime, next_observation, observation_hour AS departure_hour
    FROM weather_windows
    WHERE WindSpeed >= 10 OR Visibility < 5
    UNION ALL
    SELECT AirportID, ObservationTime, next_observation, observation_hour + 1 AS departure_hour
    FROM weather_windows
    WHERE WindSpeed >= 10 OR Visibility < 5
),
weather_stats AS (
    SELECT flight.OriginAirportID,
           COUNT(*) AS bad_weather_flights,
           ROUND(100.0 * SUM(CASE WHEN flight.Cancelled = 1 OR flight.ArrivalDelayMinutes >= 15
                                  THEN 1 ELSE 0 END)
                 / COUNT(*), 2) AS bad_weather_rate
    FROM FLIGHT AS flight
    STRAIGHT_JOIN bad_weather_windows AS weather
      ON weather.AirportID = flight.OriginAirportID
     AND weather.departure_hour = TO_DAYS(flight.ScheduledDepartureUTC) * 24 + HOUR(flight.ScheduledDepartureUTC)
     AND flight.ScheduledDepartureUTC > weather.ObservationTime
     AND flight.ScheduledDepartureUTC <= weather.ObservationTime + INTERVAL 1 HOUR
     AND (weather.next_observation IS NULL OR flight.ScheduledDepartureUTC <= weather.next_observation)
    WHERE flight.Cancelled = 1 OR flight.ArrivalDelayMinutes IS NOT NULL
    GROUP BY flight.OriginAirportID
)
SELECT airport.AirportCode AS code,
       airport.AirportName AS name,
       airport.Latitude AS lat,
       airport.Longitude AS lon,
       COALESCE(flight_stats.flights, 0) AS flights,
       flight_stats.on_time,
       flight_stats.cancel_rate,
       flight_stats.avg_delay,
       weather_stats.bad_weather_rate,
       COALESCE(weather_stats.bad_weather_flights, 0) AS bad_weather_flights
FROM AIRPORT AS airport
LEFT JOIN flight_stats ON flight_stats.OriginAirportID = airport.AirportID
LEFT JOIN weather_stats ON weather_stats.OriginAirportID = airport.AirportID
ORDER BY airport.AirportCode;
"""
MIN_WEATHER_FLIGHTS = 20
FULL_DELAY_PENALTY_MINUTES = 60

SAMPLE_AIRPORTS = (
    dict(code="SEA", name="Seattle–Tacoma", lat=47.45, lon=-122.31, flights=4100,
         on_time=86, cancel_rate=2, avg_delay=7, bad_weather_rate=23, bad_weather_flights=140),
    dict(code="ORD", name="Chicago O’Hare", lat=41.97, lon=-87.91, flights=9400,
         on_time=69, cancel_rate=5, avg_delay=22, bad_weather_rate=42, bad_weather_flights=310),
    dict(code="LAX", name="Los Angeles", lat=33.94, lon=-118.41, flights=8200,
         on_time=93, cancel_rate=1, avg_delay=3, bad_weather_rate=None, bad_weather_flights=0),
    dict(code="JFK", name="New York JFK", lat=40.64, lon=-73.78, flights=6700,
         on_time=78, cancel_rate=3, avg_delay=14, bad_weather_rate=30, bad_weather_flights=190),
)


def reliability_score(on_time, cancel_rate, avg_delay, bad_weather_rate, bad_weather_flights):
    if any(value is None for value in (on_time, cancel_rate, avg_delay)):
        return None
    delay_score = 100 * (1 - min(max(avg_delay, 0), FULL_DELAY_PENALTY_MINUTES)
                         / FULL_DELAY_PENALTY_MINUTES)
    components = [(50, on_time), (25, 100 - cancel_rate), (15, delay_score)]
    if bad_weather_rate is not None and bad_weather_flights >= MIN_WEATHER_FLIGHTS:
        components.append((10, 100 - bad_weather_rate))
    weighted_total = sum(weight * min(max(value, 0), 100) for weight, value in components)
    return round(weighted_total / sum(weight for weight, _ in components), 1)


@bp.get("/api/map/airports")
def map_airports():
    sample = os.getenv("MAP_SAMPLE_DATA") == "1"
    if not sample and not MAP_STATS_SQL:
        return jsonify({"error": "Airport stats query has not been configured."}), 503

    rows = SAMPLE_AIRPORTS if sample else query_all(MAP_STATS_SQL)
    airports = []
    for row in rows:
        airport = {"code": row["code"], "name": row["name"], "flights": int(row["flights"])}
        if row["lat"] is None or row["lon"] is None:
            continue
        for field in ("lat", "lon", "on_time", "cancel_rate", "avg_delay", "bad_weather_rate"):
            airport[field] = float(row[field]) if row[field] is not None else None
        airport["bad_weather_flights"] = int(row["bad_weather_flights"] or 0)
        airport["weather_in_score"] = (
            airport["bad_weather_rate"] is not None
            and airport["bad_weather_flights"] >= MIN_WEATHER_FLIGHTS
        )
        airport["score"] = reliability_score(
            airport["on_time"], airport["cancel_rate"], airport["avg_delay"],
            airport["bad_weather_rate"], airport["bad_weather_flights"],
        )
        airports.append(airport)
    response = jsonify(airports)
    if sample:
        response.headers["X-Map-Sample-Data"] = "1"
    return response
