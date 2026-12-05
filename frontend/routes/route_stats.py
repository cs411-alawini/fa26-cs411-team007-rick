"""Srihan: ROUTE_STATS (trigger table)."""

from flask import Blueprint, jsonify, request

from db import query_all, query_one

bp = Blueprint("route_stats", __name__)

# GET /api/route-stats?origin=&destination=
