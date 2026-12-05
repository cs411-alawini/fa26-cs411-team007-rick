"""Sreeansh: map + reliability score."""

from flask import Blueprint, jsonify, request

from db import query_all, query_one

bp = Blueprint("map_data", __name__)

# GET /api/map/airports
