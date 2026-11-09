"""Stage 4 Checkpoint 1 - Flight Delay Analytics.

Read-only Flask application using the existing Stage 3 MySQL schema.
"""

import os
import re

import pymysql
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

load_dotenv()

app = Flask(__name__)

AIRPORT_CODE_RE = re.compile(r"^[A-Za-z0-9]{2,10}$")


def get_db_connection():
    """Open a connection through the persistent Cloud SQL Auth Proxy."""
    return pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "9470")),
        user=os.getenv("DB_USER", "team"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "flight_analytics_db"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=8,
        read_timeout=30,
        autocommit=True,
    )


def query_all(sql, parameters=()):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, parameters)
            return cursor.fetchall()
    finally:
        connection.close()


def query_one(sql, parameters=()):
    rows = query_all(sql, parameters)
    return rows[0] if rows else None


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/health")
def health():
    query_one("SELECT 1 AS Connected")
    return jsonify({"status": "connected", "database": os.getenv("DB_NAME", "flight_analytics_db")})


@app.get("/api/overview")
def overview():
    result = query_one(
        """
        SELECT
            (SELECT COUNT(*) FROM FLIGHT) AS Flights,
            (SELECT COUNT(*) FROM FLIGHT_DELAY) AS FlightDelays,
            (SELECT COUNT(*) FROM WEATHER_OBSERVATION) AS WeatherObservations
        """
    )
    return jsonify(result)


@app.get("/api/airlines")
def airlines():
    return jsonify(
        query_all(
            """
            SELECT AirlineID, AirlineCode, AirlineName
            FROM AIRLINE
            ORDER BY AirlineName
            """
        )
    )


@app.get("/api/airports")
def airports():
    return jsonify(
        query_all(
            """
            SELECT AirportCode, AirportName, City, State
            FROM AIRPORT
            ORDER BY AirportCode
            """
        )
    )


def build_filters(args):
    """Create a WHERE clause from approved predicates and bound values only."""
    conditions = []
    values = []

    for field, column in (
        ("origin", "origin.AirportCode"),
        ("destination", "destination.AirportCode"),
    ):
        value = args.get(field, "").strip().upper()
        if value:
            if not AIRPORT_CODE_RE.fullmatch(value):
                raise ValueError(f"{field.capitalize()} must be a valid airport code.")
            conditions.append(f"{column} = %s")
            values.append(value)

    airline_value = args.get("airline", "").strip()
    if airline_value:
        if not airline_value.isdecimal() or len(airline_value) > 10:
            raise ValueError("Airline must be chosen from the available options.")
        conditions.append("f.AirlineID = %s")
        values.append(int(airline_value))

    where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
    return where_clause, tuple(values)


@app.get("/api/flights")
def flights():
    try:
        where_clause, parameters = build_filters(request.args)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    
    joins = """
        FROM FLIGHT f
        JOIN AIRLINE airline ON f.AirlineID = airline.AirlineID
        JOIN AIRPORT origin ON f.OriginAirportID = origin.AirportID
        JOIN AIRPORT destination ON f.DestinationAirportID = destination.AirportID
    """

    summary = query_one(
        """
        SELECT
            COUNT(*) AS TotalFlights,
            ROUND(AVG(CASE WHEN f.Cancelled = 0
                THEN f.ArrivalDelayMinutes END), 1) AS AvgArrivalDelayMinutes,
            ROUND(100.0 * SUM(CASE WHEN f.Cancelled = 1 THEN 1 ELSE 0 END)
                / NULLIF(COUNT(*), 0), 1) AS CancellationRate,
            ROUND(100.0 * SUM(CASE WHEN f.Cancelled = 0
                AND f.ArrivalDelayMinutes IS NOT NULL
                AND f.ArrivalDelayMinutes < 15 THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN f.Cancelled = 0
                AND f.ArrivalDelayMinutes IS NOT NULL THEN 1 ELSE 0 END), 0), 1)
                AS OnTimeRate
        """
        + joins
        + where_clause,
        parameters,
    )

    results = query_all(
        """
        SELECT
            f.FlightID,
            airline.AirlineName,
            airline.AirlineCode,
            f.FlightNumber,
            DATE_FORMAT(f.FlightDate, '%%Y-%%m-%%d') AS FlightDate,
            origin.AirportCode AS Origin,
            destination.AirportCode AS Destination,
            DATE_FORMAT(f.ScheduledDepartureUTC, '%%Y-%%m-%%d %%H:%%i')
                AS ScheduledDepartureUTC,
            f.DepartureDelayMinutes,
            f.ArrivalDelayMinutes,
            f.Cancelled
        """
        + joins
        + where_clause
        + " ORDER BY f.FlightDate DESC, f.FlightID DESC LIMIT 25",
        parameters,
    )
    return jsonify({"summary": summary, "flights": results})


@app.errorhandler(pymysql.MySQLError)
def handle_mysql_error(error):
    app.logger.exception("Database request failed: %s", error)
    return jsonify(
        {
            "error": (
                "MySQL is unavailable. Check that the Cloud SQL proxy is running "
                "and that the .env database settings are correct."
            )
        }
    ), 503


if __name__ == "__main__":
    app.run(
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", "8080")),
        debug=False,
    )
