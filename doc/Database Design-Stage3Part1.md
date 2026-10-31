**Note:** The advanced queries are in `Advanced Queries for Stage 3 Part 1.pdf` and the indexing analysis is in `Stage 3 Part2.pdf`, both in this doc folder. The proof of connection to database is in `connectionproofStage3Part1.png`, and the counts of database is in `countsStage3Part1.png`. All of these files are in the docs folder.

**DDL Commands**  
```sql
CREATE TABLE AIRLINE (  
    AirlineID     INT PRIMARY KEY,  
    AirlineCode   VARCHAR(10)  NOT NULL UNIQUE,  
    AirlineName   VARCHAR(100) NOT NULL  
);

CREATE TABLE AIRPORT (  
    AirportID     INT PRIMARY KEY,  
    AirportCode   VARCHAR(10)  NOT NULL UNIQUE,  
    AirportName   VARCHAR(150) NOT NULL,  
    City          VARCHAR(100),  
    State         VARCHAR(50),  
    TimeZone      VARCHAR(50)  
);

CREATE TABLE DELAY\_TYPE (  
    DelayTypeID   INT PRIMARY KEY,  
    DelayTypeName VARCHAR(50) NOT NULL UNIQUE  
);

CREATE TABLE WEATHER\_STATION (  
    StationID     VARCHAR(20) PRIMARY KEY,  
    StationName   VARCHAR(150),  
    TimeZone      VARCHAR(50)  
);

CREATE TABLE APP\_USER (  
    UserID        INT AUTO\_INCREMENT PRIMARY KEY,  
    Username      VARCHAR(50)  NOT NULL UNIQUE,  
    Email         VARCHAR(255) NOT NULL UNIQUE,  
    PasswordHash  VARCHAR(255) NOT NULL,  
    AccessLevel   VARCHAR(20)  NOT NULL DEFAULT 'user'  
);

CREATE TABLE FLIGHT (  
    FlightID              BIGINT AUTO\_INCREMENT PRIMARY KEY,  
    AirlineID             INT NOT NULL,  
    OriginAirportID       INT NOT NULL,  
    DestinationAirportID  INT NOT NULL,  
    FlightNumber          VARCHAR(10),  
    TailNumber            VARCHAR(10),  
    FlightDate            DATE NOT NULL,  
    ScheduledDepartureUTC DATETIME,  
    ActualDepartureUTC    DATETIME,  
    ScheduledArrivalUTC   DATETIME,  
    ActualArrivalUTC      DATETIME,  
    DepartureDelayMinutes INT,  
    ArrivalDelayMinutes   INT,  
    Cancelled             BOOLEAN NOT NULL DEFAULT FALSE,  
    CancellationCode      VARCHAR(5),  
    Diverted              BOOLEAN NOT NULL DEFAULT FALSE,  
    DistanceMiles         INT,  
    FOREIGN KEY (AirlineID)            REFERENCES AIRLINE(AirlineID),  
    FOREIGN KEY (OriginAirportID)      REFERENCES AIRPORT(AirportID),  
    FOREIGN KEY (DestinationAirportID) REFERENCES AIRPORT(AirportID)  
);

CREATE TABLE FLIGHT\_DELAY (  
    FlightID      BIGINT NOT NULL,  
    DelayTypeID   INT    NOT NULL,  
    DelayMinutes  INT    NOT NULL,  
    PRIMARY KEY (FlightID, DelayTypeID),  
    FOREIGN KEY (FlightID)    REFERENCES FLIGHT(FlightID) ON DELETE CASCADE,  
    FOREIGN KEY (DelayTypeID) REFERENCES DELAY\_TYPE(DelayTypeID)  
);

CREATE TABLE WEATHER\_OBSERVATION (  
    StationID        VARCHAR(20) NOT NULL,  
    ObservationTime  DATETIME    NOT NULL,  
    Temperature      DECIMAL(5,2),  
    DewPoint         DECIMAL(5,2),  
    Precipitation    DECIMAL(6,2),  
    WindSpeed        DECIMAL(5,2),  
    WindDirection    DECIMAL(5,1),  
    Visibility       DECIMAL(5,2),  
    Humidity         DECIMAL(5,2),  
    SeaLevelPressure DECIMAL(6,2),  
    PRIMARY KEY (StationID, ObservationTime),  
    FOREIGN KEY (StationID) REFERENCES WEATHER\_STATION(StationID) ON DELETE CASCADE  
);

CREATE TABLE AIRPORT\_WEATHER\_STATION (  
    AirportID     INT         NOT NULL,  
    StationID     VARCHAR(20) NOT NULL,  
    DistanceMiles DECIMAL(6,2),  
    IsPrimary     BOOLEAN NOT NULL DEFAULT FALSE,  
    PRIMARY KEY (AirportID, StationID),  
    FOREIGN KEY (AirportID) REFERENCES AIRPORT(AirportID) ON DELETE CASCADE,  
    FOREIGN KEY (StationID) REFERENCES WEATHER\_STATION(StationID) ON DELETE CASCADE  
);

CREATE TABLE SAVED\_ROUTE (  
    SavedRouteID            INT AUTO\_INCREMENT PRIMARY KEY,  
    UserID                  INT NOT NULL,  
    OriginAirportID         INT NOT NULL,  
    DestinationAirportID    INT NOT NULL,  
    PreferredAirlineID      INT NULL,  
    PreferredDepartureStart TIME,  
    PreferredDepartureEnd   TIME,  
    SavedName               VARCHAR(100),  
    FOREIGN KEY (UserID)               REFERENCES APP\_USER(UserID) ON DELETE CASCADE,  
    FOREIGN KEY (OriginAirportID)      REFERENCES AIRPORT(AirportID),  
    FOREIGN KEY (DestinationAirportID) REFERENCES AIRPORT(AirportID),  
    FOREIGN KEY (PreferredAirlineID)   REFERENCES AIRLINE(AirlineID) ON DELETE SET NULL  
);
```
