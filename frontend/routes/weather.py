"""Adi: weather impact transaction."""

from flask import Blueprint, jsonify, request

from db import query_all, query_one

bp = Blueprint("weather", __name__)

# POST /api/weather-impact/refresh, GET /api/weather-impact
