"""Rick: keyword search across airports and airlines (UNION + join + GROUP BY)."""

from flask import Blueprint, jsonify, request

from db import query_all

bp = Blueprint("search", __name__)

SEARCH_SQL = """
    SELECT 'airport' AS Type, a.AirportCode AS Code, a.AirportName AS Name, a.City,
           COUNT(f.FlightID) AS Flights
    FROM AIRPORT a
    LEFT JOIN FLIGHT f ON f.OriginAirportID = a.AirportID
    WHERE a.AirportName LIKE %s OR a.City LIKE %s OR a.AirportCode LIKE %s
    GROUP BY a.AirportID, a.AirportCode, a.AirportName, a.City
    UNION
    SELECT 'airline' AS Type, al.AirlineCode AS Code, al.AirlineName AS Name, NULL AS City,
           COUNT(f.FlightID) AS Flights
    FROM AIRLINE al
    LEFT JOIN FLIGHT f ON f.AirlineID = al.AirlineID
    WHERE al.AirlineName LIKE %s OR al.AirlineCode LIKE %s
    GROUP BY al.AirlineID, al.AirlineCode, al.AirlineName
    ORDER BY Type, Name
    LIMIT 50
"""


@bp.get("/api/search")
def keyword_search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify([])
    if len(q) > 100:
        return jsonify({"error": "Search text is too long."}), 400
    like = f"%{q}%"
    return jsonify(query_all(SEARCH_SQL, (like, like, like, like, like)))
