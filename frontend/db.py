"""Shared database helpers. Every route imports from here."""

import os

import pymysql
from dotenv import load_dotenv

load_dotenv()


def _settings():
    settings = {
        "user": os.getenv("DB_USER", "team"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "flight_analytics_db"),
        "charset": "utf8mb4",
        "cursorclass": pymysql.cursors.DictCursor,
        "connect_timeout": 8,
        "read_timeout": 30,
    }
    socket = os.getenv("DB_SOCKET")  # set on GCP: /cloudsql/<instance>
    if socket:
        settings["unix_socket"] = socket
    else:
        settings["host"] = os.getenv("DB_HOST", "127.0.0.1")
        settings["port"] = int(os.getenv("DB_PORT", "9470"))
    return settings


def get_db_connection():
    """Normal connection: every statement saves immediately."""
    return pymysql.connect(autocommit=True, **_settings())


def get_tx_connection():
    """Transaction connection: nothing saves until commit()."""
    return pymysql.connect(autocommit=False, **_settings())


def query_all(sql, parameters=()):
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, parameters)
            return cursor.fetchall()
    finally:
        connection.close()


def query_one(sql, parameters=()):
    rows = query_all(sql, parameters)
    return rows[0] if rows else None
