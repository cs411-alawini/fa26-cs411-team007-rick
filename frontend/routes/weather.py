"""Weather impact: a transaction that rebuilds WEATHER_IMPACT, plus a read route."""

from flask import Blueprint, jsonify

from db import get_tx_connection, query_all

bp = Blueprint("weather", __name__)

INSERT_SQL = """
INSERT INTO WEATHER_IMPACT (AirportID, LateFlights, AvgTempC, AvgWindSpeed, AvgVisibility, AvgPrecip, ComputedAt)
SELECT q1.*, NOW()
FROM (
    SELECT a.AirportID,
           COUNT(*)                       AS LateFlights,
           ROUND(AVG(w.Temperature), 2)   AS AvgTempC,
           ROUND(AVG(w.WindSpeed), 2)     AS AvgWindSpeed,
           ROUND(AVG(w.Visibility), 2)    AS AvgVisibility,
           ROUND(AVG(w.Precipitation), 2) AS AvgPrecip
    FROM FLIGHT f
    JOIN AIRPORT a ON f.OriginAirportID = a.AirportID
    JOIN AIRPORT_WEATHER_STATION aws ON aws.AirportID = a.AirportID AND aws.IsPrimary = 1
    JOIN WEATHER_OBSERVATION w ON w.StationID = aws.StationID
         AND w.ObservationTime >= f.ScheduledDepartureUTC - INTERVAL 1 HOUR
         AND w.ObservationTime <  f.ScheduledDepartureUTC
    WHERE f.Cancelled = 1 OR f.ArrivalDelayMinutes >= 15
    GROUP BY a.AirportID
) AS q1
"""

UPDATE_SQL = """
UPDATE WEATHER_IMPACT wi
JOIN (
    SELECT a.AirportID,
           ROUND(100.0 * COUNT(*) /
                 (SELECT COUNT(*) FROM FLIGHT f2 WHERE f2.OriginAirportID = a.AirportID), 2) AS DelayRate
    FROM FLIGHT f
    JOIN AIRPORT a ON f.OriginAirportID = a.AirportID
    WHERE f.Cancelled = 1 OR f.ArrivalDelayMinutes >= 15
    GROUP BY a.AirportID
    HAVING DelayRate > (
        SELECT 100.0 * COUNT(*) / (SELECT COUNT(*) FROM FLIGHT)
        FROM FLIGHT
        WHERE Cancelled = 1 OR ArrivalDelayMinutes >= 15
    )
) AS q2 ON wi.AirportID = q2.AirportID
SET wi.DelayRate = q2.DelayRate,
    wi.AboveAvgDelay = TRUE
"""


@bp.post("/api/weather-impact/refresh")
def refresh_weather_impact():
    """Rebuild WEATHER_IMPACT all-or-nothing inside one transaction."""
    connection = get_tx_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            connection.begin()
            cursor.execute("DELETE FROM WEATHER_IMPACT")
            cursor.execute(INSERT_SQL)
            airports = cursor.rowcount
            cursor.execute(UPDATE_SQL)
            above_average = cursor.rowcount
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    return jsonify({"airports": airports, "above_average": above_average})


@bp.get("/api/weather-impact")
def weather_impact():
    """Return the stored weather impact rows with airport names."""
    rows = query_all(
        """
        SELECT a.AirportCode, a.City, wi.LateFlights,
               wi.AvgTempC, wi.AvgWindSpeed, wi.AvgVisibility, wi.AvgPrecip,
               wi.DelayRate, wi.AboveAvgDelay,
               DATE_FORMAT(wi.ComputedAt, '%%Y-%%m-%%d %%H:%%i') AS ComputedAt
        FROM WEATHER_IMPACT wi
        JOIN AIRPORT a ON wi.AirportID = a.AirportID
        ORDER BY wi.AboveAvgDelay DESC, wi.DelayRate DESC, wi.LateFlights DESC
        """
    )
    return jsonify(rows)