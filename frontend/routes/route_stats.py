"""Srihan: ROUTE_STATS (trigger table)."""

"""Srihan: ROUTE_STATS (trigger table)."""

from flask import Blueprint, jsonify, request
from db import query_one
from routes.admin_flights import airport_code

bp = Blueprint("route_stats", __name__)

# GET /api/route-stats?origin=&destination=
@bp.get("/api/route-stats")
def route_stats():
    try:
        origin = airport_code(request.args.get("origin"))
        destination = airport_code(request.args.get("destination"))

        if origin == destination:
            raise ValueError("Origin and destination must differ.")

    except ValueError as error:
        return jsonify(error=str(error)), 400

    row = query_one("""
        SELECT
            o.AirportCode AS Origin,
            d.AirportCode AS Destination,
            COALESCE(s.TotalFlights, 0) AS TotalFlights,
            COALESCE(s.DelayedFlights, 0) AS DelayedFlights,
            COALESCE(s.CancelledFlights, 0) AS CancelledFlights
        FROM AIRPORT o CROSS JOIN AIRPORT d
        LEFT JOIN ROUTE_STATS s
            ON s.OriginAirportID = o.AirportID
            AND s.DestinationAirportID = d.AirportID
        WHERE o.AirportCode = %s
            AND d.AirportCode = %s
    """, (origin, destination))

    if not row:
        return jsonify(error="Airport not found."), 404

    return jsonify(row)