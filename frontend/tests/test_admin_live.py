"""Opt-in MySQL trigger test. Run only before deadline on authorized DB."""

import os
import unittest

from db import get_tx_connection


@unittest.skipUnless(
    os.getenv("RUN_LIVE_DB_TESTS") == "1",
    "Live DB tests disabled"
)
class LiveTriggerTests(unittest.TestCase):

    def test_insert_update_move_delete_and_rollback(self):

        connection = get_tx_connection()

        try:
            with connection.cursor() as cursor:

                cursor.execute(
                    "SELECT AirlineID FROM AIRLINE LIMIT 1"
                )

                airline = cursor.fetchone()["AirlineID"]

                cursor.execute(
                    "SELECT AirportID FROM AIRPORT "
                    "ORDER BY AirportID LIMIT 3"
                )

                a, b, c = [
                    row["AirportID"]
                    for row in cursor.fetchall()
                ]

                def counts(x, y):
                    cursor.execute("""
                        SELECT
                            TotalFlights,
                            DelayedFlights,
                            CancelledFlights
                        FROM ROUTE_STATS
                        WHERE OriginAirportID = %s
                            AND DestinationAirportID = %s
                        FOR UPDATE
                    """, (x, y))

                    row = cursor.fetchone()

                    return tuple(
                        row[k] for k in (
                            "TotalFlights",
                            "DelayedFlights",
                            "CancelledFlights"
                        )
                    ) if row else (0, 0, 0)

                base = counts(a, b)
                other = counts(a, c)

                cursor.execute("""
                    INSERT INTO FLIGHT (
                        AirlineID,
                        OriginAirportID,
                        DestinationAirportID,
                        FlightDate,
                        FlightNumber,
                        ArrivalDelayMinutes,
                        Cancelled
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    airline,
                    a,
                    b,
                    "2026-01-31",
                    "TEST",
                    5,
                    0
                ))

                fid = cursor.lastrowid

                self.assertEqual(
                    counts(a, b),
                    (base[0] + 1, base[1], base[2])
                )

                cursor.execute("""
                    UPDATE FLIGHT
                    SET ArrivalDelayMinutes = 30
                    WHERE FlightID = %s
                """, (fid,))

                self.assertEqual(
                    counts(a, b),
                    (base[0] + 1, base[1] + 1, base[2])
                )

                cursor.execute("""
                    UPDATE FLIGHT
                    SET Cancelled = 1
                    WHERE FlightID = %s
                """, (fid,))

                self.assertEqual(
                    counts(a, b),
                    (base[0] + 1, base[1], base[2] + 1)
                )

                cursor.execute("""
                    UPDATE FLIGHT
                    SET DestinationAirportID = %s
                    WHERE FlightID = %s
                """, (c, fid))

                self.assertEqual(counts(a, b), base)

                self.assertEqual(
                    counts(a, c),
                    (other[0] + 1, other[1], other[2] + 1)
                )

                cursor.execute("""
                    DELETE FROM FLIGHT
                    WHERE FlightID = %s
                """, (fid,))

                self.assertEqual(counts(a, c), other)

        finally:
            connection.rollback()
            connection.close()