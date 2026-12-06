# WEATHER_IMPACT: stores the results of the weather-impact transaction
CREATE TABLE WEATHER_IMPACT (
    AirportID      INT PRIMARY KEY,
    LateFlights    INT NOT NULL,
    AvgTempC       DECIMAL(5,2),
    AvgWindSpeed   DECIMAL(5,2),
    AvgVisibility  DECIMAL(5,2),
    AvgPrecip      DECIMAL(6,2),
    DelayRate      DECIMAL(5,2),
    AboveAvgDelay  BOOLEAN NOT NULL DEFAULT FALSE,
    ComputedAt     DATETIME NOT NULL,
    FOREIGN KEY (AirportID) REFERENCES AIRPORT(AirportID) ON DELETE CASCADE
);

# first transaction advanced query modified from Stage 3 Advanced Query 3
SELECT a.AirportID,
       COUNT(*)                       AS LateFlights,
       ROUND(AVG(w.Temperature), 2)   AS AvgTempC,
       ROUND(AVG(w.WindSpeed), 2)     AS AvgWindSpeed,
       ROUND(AVG(w.Visibility), 2)    AS AvgVisibility,
       ROUND(AVG(w.Precipitation), 2) AS AvgPrecip
FROM FLIGHT f
JOIN AIRPORT a ON f.OriginAirportID = a.AirportID
JOIN AIRPORT_WEATHER_STATION aws ON aws.AirportID = a.AirportID AND aws.IsPrimary = 1
JOIN WEATHER_OBSERVATION w ON w.StationID = aws.StationID
     AND w.ObservationTime >= f.ScheduledDepartureUTC - INTERVAL 1 HOUR
     AND w.ObservationTime <  f.ScheduledDepartureUTC
WHERE f.Cancelled = 1 OR f.ArrivalDelayMinutes >= 15
GROUP BY a.AirportID;

# second transaction advanced query that computes airports whose delay rate is above the overall average
SELECT a.AirportID,
       ROUND(100.0 * COUNT(*) /
             (SELECT COUNT(*) FROM FLIGHT f2 WHERE f2.OriginAirportID = a.AirportID), 2) AS DelayRate
FROM FLIGHT f
JOIN AIRPORT a ON f.OriginAirportID = a.AirportID
WHERE f.Cancelled = 1 OR f.ArrivalDelayMinutes >= 15
GROUP BY a.AirportID
HAVING DelayRate > (
    SELECT 100.0 * COUNT(*) / (SELECT COUNT(*) FROM FLIGHT)
    FROM FLIGHT
    WHERE Cancelled = 1 OR ArrivalDelayMinutes >= 15
);

# The weather-impact transaction: runs both advanced queries and rebuilds WEATHER_IMPACT all-or-nothing.
# REPEATABLE READ makes both queries see the same snapshot of FLIGHT, even if flights are added mid-transaction.
SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;

DELETE FROM WEATHER_IMPACT;

INSERT INTO WEATHER_IMPACT (AirportID, LateFlights, AvgTempC, AvgWindSpeed, AvgVisibility, AvgPrecip, ComputedAt)
SELECT q1.*, NOW()
FROM (
    SELECT a.AirportID,
           COUNT(*)                       AS LateFlights,
           ROUND(AVG(w.Temperature), 2)   AS AvgTempC,
           ROUND(AVG(w.WindSpeed), 2)     AS AvgWindSpeed,
           ROUND(AVG(w.Visibility), 2)    AS AvgVisibility,
           ROUND(AVG(w.Precipitation), 2) AS AvgPrecip
    FROM FLIGHT f
    JOIN AIRPORT a ON f.OriginAirportID = a.AirportID
    JOIN AIRPORT_WEATHER_STATION aws ON aws.AirportID = a.AirportID AND aws.IsPrimary = 1
    JOIN WEATHER_OBSERVATION w ON w.StationID = aws.StationID
         AND w.ObservationTime >= f.ScheduledDepartureUTC - INTERVAL 1 HOUR
         AND w.ObservationTime <  f.ScheduledDepartureUTC
    WHERE f.Cancelled = 1 OR f.ArrivalDelayMinutes >= 15
    GROUP BY a.AirportID
) AS q1;

UPDATE WEATHER_IMPACT wi
JOIN (
    SELECT a.AirportID,
           ROUND(100.0 * COUNT(*) /
                 (SELECT COUNT(*) FROM FLIGHT f2 WHERE f2.OriginAirportID = a.AirportID), 2) AS DelayRate
    FROM FLIGHT f
    JOIN AIRPORT a ON f.OriginAirportID = a.AirportID
    WHERE f.Cancelled = 1 OR f.ArrivalDelayMinutes >= 15
    GROUP BY a.AirportID
    HAVING DelayRate > (
        SELECT 100.0 * COUNT(*) / (SELECT COUNT(*) FROM FLIGHT)
        FROM FLIGHT
        WHERE Cancelled = 1 OR ArrivalDelayMinutes >= 15
    )
) AS q2 ON wi.AirportID = q2.AirportID
SET wi.DelayRate = q2.DelayRate,
    wi.AboveAvgDelay = TRUE;

COMMIT;