"""Srihan: FLIGHT CRUD."""

import os
import hmac
import re
from datetime import date, datetime

import pymysql
from flask import Blueprint, jsonify, request

from db import query_all, query_one, get_tx_connection

bp = Blueprint("admin_flights", __name__)

# GET/POST/PUT/DELETE /api/admin/flights
COLUMNS = (
    "AirlineID", "OriginAirportID", "DestinationAirportID", "FlightNumber",
    "TailNumber", "FlightDate", "ScheduledDepartureUTC", "ActualDepartureUTC",
    "ScheduledArrivalUTC", "ActualArrivalUTC", "DepartureDelayMinutes",
    "ArrivalDelayMinutes", "Cancelled", "CancellationCode", "Diverted",
    "DistanceMiles",
)

SELECT_FLIGHT = """
    SELECT f.*, CAST(f.FlightID AS CHAR) AS FlightIDText,
           a.AirlineName, a.AirlineCode, o.AirportCode AS Origin,
           d.AirportCode AS Destination
    FROM FLIGHT f JOIN AIRLINE a ON a.AirlineID = f.AirlineID
    JOIN AIRPORT o ON o.AirportID = f.OriginAirportID
    JOIN AIRPORT d ON d.AirportID = f.DestinationAirportID
"""


@bp.before_request
def protect_writes():
    if request.method not in ("POST", "PUT", "DELETE"):
        return None

    token = os.getenv("ADMIN_TOKEN", "")

    if not token and (
        os.getenv("K_SERVICE")
        or os.getenv("DB_SOCKET")
        or request.remote_addr not in ("127.0.0.1", "::1")
    ):
        return jsonify(
            error="Admin writes are disabled until ADMIN_TOKEN is configured."
        ), 403

    if token and not hmac.compare_digest(
        request.headers.get("X-Admin-Token", "").encode(),
        token.encode()
    ):
        return jsonify(error="A valid admin token is required."), 403


def integer(value, field, required=False, minimum=-2147483648):
    if value is None or value == "":
        if required:
            raise ValueError(f"{field} is required.")
        return None

    if isinstance(value, bool) or not re.fullmatch(r"-?[0-9]+", str(value)):
        raise ValueError(f"{field} must be an integer.")

    number = int(value)

    if not minimum <= number <= 2147483647:
        raise ValueError(f"{field} is out of range.")

    return number


def flag(value, field):
    if value is True or type(value) is int and value == 1:
        return 1

    if value is False or type(value) is int and value == 0:
        return 0

    raise ValueError(f"{field} must be true or false.")


def airport_code(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9]{2,10}", value.strip()
    ):
        raise ValueError("Enter a valid airport code.")

    return value.strip().upper()


def validate(data, cursor):
    if not isinstance(data, dict):
        raise ValueError("A JSON object is required.")

    airline = integer(data.get("AirlineID"), "AirlineID", True, 1)

    origin = airport_code(data.get("Origin"))
    destination = airport_code(data.get("Destination"))

    if origin == destination:
        raise ValueError("Origin and destination must differ.")

    cursor.execute(
        "SELECT AirlineID FROM AIRLINE WHERE AirlineID = %s",
        (airline,)
    )

    if not cursor.fetchone():
        raise ValueError("Airline does not exist.")

    ids = []

    for code in (origin, destination):
        cursor.execute(
            "SELECT AirportID FROM AIRPORT WHERE AirportCode = %s",
            (code,)
        )

        row = cursor.fetchone()

        if not row:
            raise ValueError(f"Airport {code} does not exist.")

        ids.append(row["AirportID"])

    values = dict(
        AirlineID=airline,
        OriginAirportID=ids[0],
        DestinationAirportID=ids[1]
    )

    for field, limit in (
        ("FlightNumber", 10),
        ("TailNumber", 10),
        ("CancellationCode", 5)
    ):
        value = data.get(field)

        if value is not None and (
            not isinstance(value, str) or len(value.strip()) > limit
        ):
            raise ValueError(
                f"{field} must have at most {limit} characters."
            )

        values[field] = (
            value.strip() or None if value is not None else None
        )

    try:
        values["FlightDate"] = date.fromisoformat(
            data.get("FlightDate", "")
        )

    except (TypeError, ValueError):
        raise ValueError("FlightDate must be a valid date.")

    for field in (
        "ScheduledDepartureUTC",
        "ActualDepartureUTC",
        "ScheduledArrivalUTC",
        "ActualArrivalUTC"
    ):
        value = data.get(field)

        try:
            parsed = datetime.fromisoformat(value) if value else None

            if parsed and parsed.tzinfo is not None:
                raise ValueError()

            values[field] = parsed

        except (TypeError, ValueError):
            raise ValueError(
                f"{field} must be a valid UTC date and time."
            )

    for field in (
        "DepartureDelayMinutes",
        "ArrivalDelayMinutes",
        "DistanceMiles"
    ):
        values[field] = integer(
            data.get(field),
            field,
            minimum=0 if field == "DistanceMiles" else -2147483648
        )

    for field in ("Cancelled", "Diverted"):
        values[field] = flag(data.get(field, False), field)

    if ids[0] == ids[1]:
        raise ValueError("Origin and destination must differ.")

    if not values["Cancelled"]:
        values["CancellationCode"] = None

    return tuple(values[field] for field in COLUMNS)


def serialize(row):
    result = dict(row)

    result["FlightID"] = str(
        result.pop("FlightIDText", result["FlightID"])
    )

    for key, value in result.items():
        if isinstance(value, (datetime, date)):
            result[key] = value.isoformat()

    return result


@bp.get("/api/admin/flights/<int:flight_id>")
def read_flight(flight_id):
    row = query_one(
        SELECT_FLIGHT + " WHERE f.FlightID = %s",
        (flight_id,)
    )

    if row:
        return jsonify(serialize(row))

    return jsonify(error="Flight not found."), 404


@bp.get("/api/admin/flights")
def list_flights():
    try:
        conditions = []
        params = []

        for field, column in (
            ("origin", "o.AirportCode"),
            ("destination", "d.AirportCode")
        ):
            if request.args.get(field):
                conditions.append(column + " = %s")
                params.append(airport_code(request.args[field]))

        where = (
            " WHERE " + " AND ".join(conditions)
            if conditions else ""
        )

        rows = query_all(
            SELECT_FLIGHT
            + where
            + " ORDER BY f.FlightDate DESC, f.FlightID DESC LIMIT 25",
            tuple(params)
        )

        return jsonify([serialize(row) for row in rows])

    except ValueError as error:
        return jsonify(error=str(error)), 400


def mutate(action, flight_id=None):
    connection = get_tx_connection()

    try:
        with connection.cursor() as cursor:
            old = None

            if action != "create":
                cursor.execute(
                    "SELECT FlightID FROM FLIGHT "
                    "WHERE FlightID = %s FOR UPDATE",
                    (flight_id,)
                )

                if not cursor.fetchone():
                    connection.rollback()
                    return jsonify(error="Flight not found."), 404

                cursor.execute(
                    SELECT_FLIGHT + " WHERE f.FlightID = %s",
                    (flight_id,)
                )

                old = serialize(cursor.fetchone())

            if action == "delete":
                cursor.execute(
                    "DELETE FROM FLIGHT WHERE FlightID = %s",
                    (flight_id,)
                )

                result = {
                    "FlightID": str(flight_id),
                    "deleted": True,
                    "Origin": old["Origin"],
                    "Destination": old["Destination"]
                }

            else:
                data = request.get_json(silent=True)

                if not isinstance(data, dict):
                    raise ValueError("A JSON object is required.")

                # Preserve fields omitted by a partial edit.
                if old:
                    data = {**old, **data}

                    for field in ("Cancelled", "Diverted"):
                        data[field] = (
                            int(data[field])
                            if type(data[field]) is int
                            else data[field]
                        )

                values = validate(data, cursor)

                if action == "create":
                    cursor.execute(
                        "INSERT INTO FLIGHT ("
                        + ", ".join(COLUMNS)
                        + ") VALUES ("
                        + ", ".join(["%s"] * len(COLUMNS))
                        + ")",
                        values
                    )

                    flight_id = cursor.lastrowid

                else:
                    cursor.execute(
                        "UPDATE FLIGHT SET "
                        + ", ".join(
                            column + " = %s" for column in COLUMNS
                        )
                        + " WHERE FlightID = %s",
                        values + (flight_id,)
                    )

                cursor.execute(
                    SELECT_FLIGHT + " WHERE f.FlightID = %s",
                    (flight_id,)
                )

                result = serialize(cursor.fetchone())

                if old:
                    result["PreviousOrigin"] = old["Origin"]
                    result["PreviousDestination"] = old["Destination"]

        connection.commit()

        return jsonify(result), 201 if action == "create" else 200

    except ValueError as error:
        connection.rollback()
        return jsonify(error=str(error)), 400

    except pymysql.MySQLError as error:
        connection.rollback()

        code = error.args[0] if error.args else None

        if code in (1062, 1264, 1292, 1406, 1451, 1452, 3819, 1048):
            return jsonify(
                error="The database rejected the flight. "
                "Check required fields, constraints and references."
            ), 400

        if code in (1205, 1213):
            return jsonify(
                error="Concurrent database update. Please retry."
            ), 409

        raise

    finally:
        connection.close()


@bp.post("/api/admin/flights")
def create_flight():
    return mutate("create")


@bp.put("/api/admin/flights/<int:flight_id>")
def update_flight(flight_id):
    return mutate("update", flight_id)


@bp.delete("/api/admin/flights/<int:flight_id>")
def delete_flight(flight_id):
    return mutate("delete", flight_id)