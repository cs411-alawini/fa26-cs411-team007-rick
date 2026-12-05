"""Rick: stored procedure route."""

from flask import Blueprint, jsonify, request

from db import query_all, query_one

bp = Blueprint("reliability", __name__)

# GET /api/route-reliability?origin=&destination=
