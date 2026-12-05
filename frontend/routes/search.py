"""Rick: keyword search."""

from flask import Blueprint, jsonify, request

from db import query_all, query_one

bp = Blueprint("search", __name__)

# GET /api/search?q=
