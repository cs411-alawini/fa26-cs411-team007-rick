-- Sreeansh: AIRPORT lat/long + map stats query

ALTER TABLE AIRPORT
    ADD COLUMN Latitude DECIMAL(8,6),
    ADD COLUMN Longitude DECIMAL(9,6);

UPDATE AIRPORT AS airport
JOIN (
    SELECT 'ATL' AS AirportCode, 33.636700 AS Latitude, -84.428101 AS Longitude
    UNION ALL SELECT 'BOS', 42.361970, -71.007900
    UNION ALL SELECT 'CLT', 35.214001, -80.943100
    UNION ALL SELECT 'DCA', 38.852100, -77.037697
    UNION ALL SELECT 'DEN', 39.860027, -104.673792
    UNION ALL SELECT 'DFW', 32.896801, -97.038002
    UNION ALL SELECT 'DTW', 42.213770, -83.353786
    UNION ALL SELECT 'EWR', 40.689400, -74.170545
    UNION ALL SELECT 'IAH', 29.984400, -95.341400
    UNION ALL SELECT 'LAS', 36.083361, -115.151817
    UNION ALL SELECT 'LAX', 33.942501, -118.407997
    UNION ALL SELECT 'LGA', 40.777199, -73.872597
    UNION ALL SELECT 'MCO', 28.429399, -81.308998
    UNION ALL SELECT 'MIA', 25.796011, -80.289751
    UNION ALL SELECT 'ORD', 41.978600, -87.904800
    UNION ALL SELECT 'PHX', 33.435302, -112.005905
    UNION ALL SELECT 'SEA', 47.447943, -122.310276
    UNION ALL SELECT 'SFO', 37.619806, -122.374821
    UNION ALL SELECT 'SLC', 40.788860, -111.979866
) AS coordinates ON airport.AirportCode = coordinates.AirportCode
SET airport.Latitude = coordinates.Latitude,
    airport.Longitude = coordinates.Longitude;

WITH flight_stats AS (
    SELECT OriginAirportID,
           COUNT(*) AS flights,
           ROUND(100.0 * SUM(CASE WHEN Cancelled = 0 AND ArrivalDelayMinutes < 15
                                  THEN 1 ELSE 0 END)
                 / NULLIF(COUNT(CASE WHEN Cancelled = 0 THEN ArrivalDelayMinutes END), 0), 2) AS on_time,
           ROUND(100.0 * SUM(CASE WHEN Cancelled = 1 THEN 1 ELSE 0 END)
                 / COUNT(*), 2) AS cancel_rate,
           ROUND(AVG(CASE WHEN Cancelled = 0 THEN ArrivalDelayMinutes END), 2) AS avg_delay
    FROM FLIGHT
    GROUP BY OriginAirportID
),
primary_stations AS (
    SELECT AirportID, MIN(StationID) AS StationID
    FROM AIRPORT_WEATHER_STATION
    WHERE IsPrimary = 1
    GROUP BY AirportID
),
weather_windows AS (
    SELECT station.AirportID,
           weather.ObservationTime,
           LEAD(weather.ObservationTime) OVER (
               PARTITION BY station.AirportID ORDER BY weather.ObservationTime
           ) AS next_observation,
           TO_DAYS(weather.ObservationTime) * 24 + HOUR(weather.ObservationTime) AS observation_hour,
           weather.WindSpeed,
           weather.Visibility
    FROM primary_stations AS station
    JOIN WEATHER_OBSERVATION AS weather ON weather.StationID = station.StationID
),
bad_weather_windows AS (
    SELECT AirportID, ObservationTime, next_observation, observation_hour AS departure_hour
    FROM weather_windows
    WHERE WindSpeed >= 10 OR Visibility < 5
    UNION ALL
    SELECT AirportID, ObservationTime, next_observation, observation_hour + 1 AS departure_hour
    FROM weather_windows
    WHERE WindSpeed >= 10 OR Visibility < 5
),
weather_stats AS (
    SELECT flight.OriginAirportID,
           COUNT(*) AS bad_weather_flights,
           ROUND(100.0 * SUM(CASE WHEN flight.Cancelled = 1 OR flight.ArrivalDelayMinutes >= 15
                                  THEN 1 ELSE 0 END)
                 / COUNT(*), 2) AS bad_weather_rate
    FROM FLIGHT AS flight
    STRAIGHT_JOIN bad_weather_windows AS weather
      ON weather.AirportID = flight.OriginAirportID
     AND weather.departure_hour = TO_DAYS(flight.ScheduledDepartureUTC) * 24 + HOUR(flight.ScheduledDepartureUTC)
     AND flight.ScheduledDepartureUTC > weather.ObservationTime
     AND flight.ScheduledDepartureUTC <= weather.ObservationTime + INTERVAL 1 HOUR
     AND (weather.next_observation IS NULL OR flight.ScheduledDepartureUTC <= weather.next_observation)
    WHERE flight.Cancelled = 1 OR flight.ArrivalDelayMinutes IS NOT NULL
    GROUP BY flight.OriginAirportID
)
SELECT airport.AirportCode AS code,
       airport.AirportName AS name,
       airport.Latitude AS lat,
       airport.Longitude AS lon,
       COALESCE(flight_stats.flights, 0) AS flights,
       flight_stats.on_time,
       flight_stats.cancel_rate,
       flight_stats.avg_delay,
       weather_stats.bad_weather_rate,
       COALESCE(weather_stats.bad_weather_flights, 0) AS bad_weather_flights
FROM AIRPORT AS airport
LEFT JOIN flight_stats ON flight_stats.OriginAirportID = airport.AirportID
LEFT JOIN weather_stats ON weather_stats.OriginAirportID = airport.AirportID
ORDER BY airport.AirportCode;
