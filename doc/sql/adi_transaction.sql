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