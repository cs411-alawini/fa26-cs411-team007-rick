-- ===== Rick: sp_route_reliability =====
-- Compares airlines on one route (origin -> destination airport codes).
-- Result set 1: per-airline on-time %, avg delay, cancel rate, with a reliable/mixed/avoid label.
--   On-time % = arrived < 15 min late, out of non-cancelled flights with an arrival delay value
--   (same definition as the flight search summary). Cancel rate = cancelled / all flights.
-- Result set 2: top 5 delay causes on the route.
-- If the route has fewer than 20 flights, returns one "not enough data" row and an empty causes set.
-- Run from the mysql client (DELIMITER is a client command):
--   mysql -h 127.0.0.1 -P 9470 -u team -p flight_analytics_db < doc/sql/rick_procedure.sql

DROP PROCEDURE IF EXISTS sp_route_reliability;
DELIMITER //
CREATE PROCEDURE sp_route_reliability(IN p_origin VARCHAR(10), IN p_dest VARCHAR(10))
BEGIN
  DECLARE v_total INT DEFAULT 0;

  SELECT COUNT(*) INTO v_total
  FROM FLIGHT f
  JOIN AIRPORT o ON o.AirportID = f.OriginAirportID
  JOIN AIRPORT d ON d.AirportID = f.DestinationAirportID
  WHERE o.AirportCode = p_origin AND d.AirportCode = p_dest;

  IF v_total < 20 THEN
    SELECT 'N/A' AS Airline, v_total AS Flights, NULL AS OnTimePct,
           NULL AS AvgDelay, NULL AS CancelRate,
           'not enough data' AS Label;
    SELECT '' AS DelayType, 0 AS Occurrences, 0 AS AvgMinutes
    FROM DUAL WHERE FALSE;
  ELSE
    SELECT Airline, Flights, OnTimePct, AvgDelay, CancelRate,
      CASE
        WHEN OnTimePct >= 80 AND CancelRate < 2  THEN 'reliable'
        WHEN OnTimePct <  65 OR  CancelRate >= 5 THEN 'avoid'
        ELSE 'mixed'
      END AS Label
    FROM (
      SELECT al.AirlineName AS Airline,
             COUNT(*) AS Flights,
             ROUND(100 * SUM(CASE WHEN f.Cancelled = 0 AND f.ArrivalDelayMinutes < 15 THEN 1 ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN f.Cancelled = 0 AND f.ArrivalDelayMinutes IS NOT NULL THEN 1 ELSE 0 END), 0), 1) AS OnTimePct,
             ROUND(AVG(CASE WHEN f.Cancelled = 0 THEN f.ArrivalDelayMinutes END), 1) AS AvgDelay,
             ROUND(100 * SUM(CASE WHEN f.Cancelled = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS CancelRate
      FROM FLIGHT f
      JOIN AIRLINE al ON al.AirlineID = f.AirlineID
      JOIN AIRPORT o  ON o.AirportID  = f.OriginAirportID
      JOIN AIRPORT d  ON d.AirportID  = f.DestinationAirportID
      WHERE o.AirportCode = p_origin AND d.AirportCode = p_dest
      GROUP BY al.AirlineID, al.AirlineName
    ) t
    ORDER BY OnTimePct DESC;

    SELECT dt.DelayTypeName AS DelayType,
           COUNT(*) AS Occurrences,
           ROUND(AVG(fd.DelayMinutes), 1) AS AvgMinutes
    FROM FLIGHT f
    JOIN FLIGHT_DELAY fd ON fd.FlightID = f.FlightID
    JOIN DELAY_TYPE dt   ON dt.DelayTypeID = fd.DelayTypeID
    JOIN AIRPORT o       ON o.AirportID = f.OriginAirportID
    JOIN AIRPORT d       ON d.AirportID = f.DestinationAirportID
    WHERE o.AirportCode = p_origin AND d.AirportCode = p_dest
    GROUP BY dt.DelayTypeID, dt.DelayTypeName
    ORDER BY Occurrences DESC
    LIMIT 5;
  END IF;
END //
DELIMITER ;

-- ===== Rick: keyword search (used by routes/search.py) =====
-- UNION of matching airports and airlines, each with a flight count (LEFT JOIN keeps zero-flight rows).
-- SELECT 'airport' AS Type, a.AirportCode AS Code, a.AirportName AS Name, a.City,
--        COUNT(f.FlightID) AS Flights
-- FROM AIRPORT a
-- LEFT JOIN FLIGHT f ON f.OriginAirportID = a.AirportID
-- WHERE a.AirportName LIKE ? OR a.City LIKE ? OR a.AirportCode LIKE ?
-- GROUP BY a.AirportID, a.AirportCode, a.AirportName, a.City
-- UNION
-- SELECT 'airline' AS Type, al.AirlineCode AS Code, al.AirlineName AS Name, NULL AS City,
--        COUNT(f.FlightID) AS Flights
-- FROM AIRLINE al
-- LEFT JOIN FLIGHT f ON f.AirlineID = al.AirlineID
-- WHERE al.AirlineName LIKE ? OR al.AirlineCode LIKE ?
-- GROUP BY al.AirlineID, al.AirlineCode, al.AirlineName
-- ORDER BY Type, Name
-- LIMIT 50;
