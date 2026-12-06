"""Rick: compare airlines on a route using the sp_route_reliability stored procedure."""

import re

from flask import Blueprint, jsonify, request

from db import get_db_connection

bp = Blueprint("reliability", __name__)

AIRPORT_CODE_RE = re.compile(r"^[A-Za-z0-9]{2,10}$")


@bp.get("/api/route-reliability")
def route_reliability():
    origin = request.args.get("origin", "").strip().upper()
    dest = request.args.get("dest", "").strip().upper()
    if not (AIRPORT_CODE_RE.fullmatch(origin) and AIRPORT_CODE_RE.fullmatch(dest)):
        return jsonify({"error": "Enter valid origin and destination airport codes."}), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("CALL sp_route_reliability(%s, %s)", (origin, dest))
            airlines = cursor.fetchall()
            cursor.nextset()
            causes = cursor.fetchall()
            while cursor.nextset():
                pass
    finally:
        connection.close()
    return jsonify({"airlines": airlines, "causes": causes})
