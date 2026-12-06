# CHECK constraints for flight_analytics_db
# Step 1 for each: count rows that break the rule (should be 0)
# Step 2: add the constraint

# 1. FLIGHT: origin and destination must be different (tuple-level)
SELECT COUNT(*) FROM FLIGHT WHERE OriginAirportID = DestinationAirportID;

ALTER TABLE FLIGHT
  ADD CONSTRAINT chk_flight_diff_airports CHECK (OriginAirportID <> DestinationAirportID);

# 2. SAVED_ROUTE: origin and destination must be different (tuple-level)
SELECT COUNT(*) FROM SAVED_ROUTE WHERE OriginAirportID = DestinationAirportID;

ALTER TABLE SAVED_ROUTE
  ADD CONSTRAINT chk_route_diff_airports CHECK (OriginAirportID <> DestinationAirportID);

# 3. WEATHER_OBSERVATION: readings must be in valid ranges (attribute-level)
SELECT COUNT(*) FROM WEATHER_OBSERVATION
WHERE Humidity < 0 OR Humidity > 100
   OR WindSpeed < 0
   OR Visibility < 0
   OR Precipitation < 0;

ALTER TABLE WEATHER_OBSERVATION
  ADD CONSTRAINT chk_weather_ranges CHECK (
        Humidity BETWEEN 0 AND 100
    AND WindSpeed >= 0
    AND Visibility >= 0
    AND Precipitation >= 0
  );

# 4. FLIGHT_DELAY: delay minutes must be positive (attribute-level)
SELECT COUNT(*) FROM FLIGHT_DELAY WHERE DelayMinutes <= 0;

ALTER TABLE FLIGHT_DELAY
  ADD CONSTRAINT chk_delay_positive CHECK (DelayMinutes > 0);
