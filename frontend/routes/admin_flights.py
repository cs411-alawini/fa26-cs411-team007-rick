"""Srihan: FLIGHT CRUD."""

from flask import Blueprint, jsonify, request

from db import query_all, query_one

bp = Blueprint("admin_flights", __name__)

# GET/POST/PUT/DELETE /api/admin/flights
