**Diagram: [link](https://github.com/cs411-alawini/fa26-cs411-team007-rick/blob/main/doc/ERD_Diagram.pdf)**

**Relational Schema**

```json
AIRLINE(
    AirlineID:INT [PK],
    AirlineCode:VARCHAR,
    AirlineName:VARCHAR
)

AIRPORT(
    AirportID:INT [PK],
    AirportCode:VARCHAR,
    AirportName:VARCHAR,
    City:VARCHAR,
    State:VARCHAR,
    TimeZone:VARCHAR
)

FLIGHT(
    FlightID:BIGINT [PK],
    AirlineID:INT [FK to AIRLINE.AirlineID],
    OriginAirportID:INT [FK to AIRPORT.AirportID],
    DestinationAirportID:INT [FK to AIRPORT.AirportID],
    FlightNumber:VARCHAR,
    TailNumber:VARCHAR,
    FlightDate:DATE,
    ScheduledDepartureUTC:DATETIME,
    ActualDepartureUTC:DATETIME,
    ScheduledArrivalUTC:DATETIME,
    ActualArrivalUTC:DATETIME,
    DepartureDelayMinutes:INT,
    ArrivalDelayMinutes:INT,
    Cancelled:BOOLEAN,
    CancellationCode:VARCHAR,
    Diverted:BOOLEAN,
    DistanceMiles:INT
)

DELAY_TYPE(
    DelayTypeID:INT [PK],
    DelayTypeName:VARCHAR
)

FLIGHT_DELAY(
    FlightID:BIGINT [PK, FK to FLIGHT.FlightID],
    DelayTypeID:INT [PK, FK to DELAY_TYPE.DelayTypeID],
    DelayMinutes:INT
)

WEATHER_STATION(
    StationID:VARCHAR [PK],
    StationName:VARCHAR,
    TimeZone:VARCHAR
)

WEATHER_OBSERVATION(
    StationID:VARCHAR [PK, FK to WEATHER_STATION.StationID],
    ObservationTime:DATETIME [PK],
    Temperature:DECIMAL,
    DewPoint:DECIMAL,
    Precipitation:DECIMAL,
    WindSpeed:DECIMAL,
    WindDirection:DECIMAL,
    Visibility:DECIMAL,
    Humidity:DECIMAL,
    SeaLevelPressure:DECIMAL
)

AIRPORT_WEATHER_STATION(
    AirportID:INT [PK, FK to AIRPORT.AirportID],
    StationID:VARCHAR [PK, FK to WEATHER_STATION.StationID],
    DistanceMiles:DECIMAL,
    IsPrimary:BOOLEAN
)

APP_USER(
    UserID:INT [PK],
    Username:VARCHAR,
    Email:VARCHAR,
    PasswordHash:VARCHAR,
    AccessLevel:VARCHAR
)

SAVED_ROUTE(
    SavedRouteID:INT [PK],
    UserID:INT [FK to APP_USER.UserID],
    OriginAirportID:INT [FK to AIRPORT.AirportID],
    DestinationAirportID:INT [FK to AIRPORT.AirportID],
    PreferredAirlineID:INT [FK to AIRLINE.AirlineID],
    PreferredDepartureStart:TIME,
    PreferredDepartureEnd:TIME,
    SavedName:VARCHAR
)

```

1\. Assumptions / Descriptions / Explanation   
Entities:

* **AIRLINE:** Each carrier will be given a unique code and name. It is its own entity because the name depends on the airline, and storing it in FLIGHT will repeat it on millions of rows.   
* **AIRPORT:** Each airport will be given its own unique code, name, city, state, and time zone. This is an entity because it is a key factor in flight origin, flight destination, saved-route endpoint, and weather- station anchor. We will assume that each airport belongs to an exact time zone.   
* **FLIGHT:** For a flight one row is one flight that operated or canceled on specific dates. We will also have a surrogate key where the flight ID is made up of numbers we assign. The reason we have no natural key is because the same airline and the same flight number can show up many times and repeat on many different days and can cover multiple lakes in one day. So Airline and flight numbers cannot pick out one row. Each flight has exactly one Airline and one airport of origin, while also having a destination airport. All times will be stored in UTC so delays can be compared fairly across time zones. If a flight time or delayed minutes is showing no that means the fight has been canceled and the fight never was completed. In turn cancellation code would only have a value if it was truly canceled. Tail number usually would stay a plain attribute because most applications do not require details on the aircraft, but if it did it would make a separate attribute called AIRCRAFT entity.   
* **DELAY\_TYPE:** The delay tab would be a lookup table that shows reasons for delaying for example carrier, weather, National Air System, security, and late aircraft. We set this as an entity because if we were to add new clauses of delay we wouldn't have to change the structure of the table with millions of records. Also most flights will only have one or two causes which will leave a lot of the rows null or zero. And later on new causes can be added without changing the schema.   
* **FLIGHT\_DELAY:** This will be an associative entity that will be linked to flight and delay time. Flights can have several delay clauses at once and each delay can be applied to many other flights. Flight delay will be a table that records how many minutes of delay each cause contributed to each flight.    
* **WEATHER\_STATION:** Age weather stations will have a unique idea, a name, and a time zone. It is separated from the airport because stations are not always on the airport grounds, one station can have several airports and one airport can have several stations. Therefore putting station details in their own table makes shared stations names and time zones stored once. The time zone also lives here because observation times are stored at UTC and converted locally for display. We will also assume that each station has one time zone.    
* **WEATHER\_OBSERVATION:** Weather observation will be one set of weather readings from one station at a moment. This is a weak entity as it identifies by station plus observation time but has no meaning without knowing where and when it is taken. It is an entity and not an attribute because the station records many readings over time and each one needs its own row. We will also assume that timestamps are in UTC and readings arrive roughly every hour. Otherwise if a station reports no value we will assume the individual readings to be NULL.    
* **AIRPORT\_WEATHER\_STATION:** This will also be an Associated entity link between airport and weather stations. One airport can have several stations and one station can have several airports with so many relationships. Each role stores one airport and station pair. DistantMiles also describes the specific pair so it cannot sit on either side. And IsPrimary marks the default station for an airport and depends on the pair but a station can be primary for one airport and a backup for another. The primary key is airport ID and station ID so the pair appears only once and we assume each airport has exactly one primary station.   
* **APP\_USER:** The app user will be an application account with unique ID, username, and emails. It is its own entity because the account independently saves routes and stores account details on SAVED\_ROUTE which would repeat them on every route. Passwords will be stored as hashes and AccessLevel will be a single edge attribute as we will assume one row per user and multiple rows will require a role entity. Username and emails are both unique so each candidate will be alongside a UserID.   
* **SAVED\_ROUTE:** See where I would hold a user's origin and destination pair with optional preferred Airlines and departure windows. It is an entry because users can save many routes with each having its own setting and storing them on APP\_USER which would need a fixed number of columns. A surrogate key called SavedRouteID is used because users might save the same airport pair more than once with different preferences. The origin and destination must be different and must both reference AIRPORT. While the preferred airline and time windows are optional and NULL would mean no preference. We'll also add a feature where SavedName is a label that the user chooses and each route belongs to exactly one user. 

2\. Relationships

* **AIRLINE to FLIGHT (1:N):** The cardinality is 1:N which means one to many**.** An airline can operate many flights while each flight is operated by exactly one airline**.** An ally can operate multiple flights across multiple days and routes. Since each flight is operated by exactly one Airline so the foreign AirlineID sits in FLIGHT. We'll also assume that there will be no codeshares so only one operating carrier is recorded. A flight must also have an airline but an airline can exist with no flight options yet.    
* **AIRPORT to FLIGHT (1:N, twice):** The cardinality is two separate 1:N links which are one for the origin and one for the destination. An airport can be the origin of many flights and destinations of many flights but each flight has exactly one airport they are coming from and one destination airport. Each flight departs from exactly one airport and arrives at exactly one other airport. Other information that we need is that an airport can be the origin or a destination of many flights. This model will have two foreign keys FLIGHT, OriginAirportID and DestinationAirportID. Both of these Keys will be referencing AIRPORT, because the airport plays two roles. A flight is one leg so a trip that has multiple stops will be stored as separate flights. Both the foreign keys are necessary and we will assume that the origin and the destination will be different places.    
* **FLIGHT to DELAY\_TYPE (M:N):** The cardinality of this is M:N which is many to many. A fly can have several delays while a delay can also cause many flights to become delayed. A fly can have several delayed causes at once. A relational database would not be able to store this information directly so we must hold it in the FLIGHT\_DELAY section which would hold one row per flight and pair. FLIGHT\_DELAY will also store DelayMinutes which shows the amount of minutes depending on both the flight and causes. We will not incorporate null values and assume all existing roles have more than zero minutes.    
* **AIRPORT to WEATHER\_STATION (M:N):** The cardinality of this is M:N which is many to many. An airport can use several weather stations while a weather station can also use several airports. Similar to the above situation, the relational database cannot store many-to-many directly so AIRPORT\_WEATHER\_STATION holds one row per airport and station pair. The link table will store DistanceMiles and IsPrimary since both describe a specific pair. We will also assume that each airport has at least one station and exactly one primary station enforced by the application.    
* **WEATHER\_STATION to WEATHER\_OBSERVATION (1:N):** The cardinality of this is 1:N which is one to many. The reason being a station records many observations over time but each observation can only belong to one station. The StationID will sit in a WEATHER\_OBSERVATION because it holds multiple information for the stations. Every observation must have a station but a station can exist with no readings. We'll also assume that timestamps are in UTC and when deleting a station it deletes the observations.    
* **APP\_USER to SAVED\_ROUTE (1:N):** The cardinality of this is 1:N which is one to many. A user can save many routes but each route belongs to only one user. A foreign key UserID will sit and SAVED\_ROUTE because it is on the 'many' side. We'll also assume that routes are private and not shared. Every route will be required to have an owner but some owners can have zero routes. We'll also assume that deleting a user would delete their saved routes   
* **SAVED\_ROUTE to AIRPORT and AIRLINE (N:1):** The cardinality of this is N:1 which is many to one. Each saved route can have one origin airport, destination airport, or one preferred airline but an airport can appear in many saved routes and an airline can also be preferred in many saved routes. Origin and destination must be mandatory and must be different while the preferred airline can be optional. All foreign keys will sit in SAVED\_ROUTE because it is the "many" side. 

3\. Design:

* We will start off by creating one wide table in the style of a raw flight on time data which each would have the flight, airline name, origin, and destination of airport details. Also, five delay cause columns will be created and a weather reading while having a user preferences column.   
* **1NF: Converted repeating delay-cause columns to rows in FLIGHT\_DELAY, and weather to rows for WEATHER\_OBSERVATION**  
* **2NF: split attributes that only depend on part of a key into their own tables (delay type names, station details).**  
* **3NF:** moved any attributes that were not just about the flight (such as airline names, airport information, user information) to separate tables.  
* **BCNF:** every determinant is a candidate key.  
* **Exception:** DistanceMiles and delay-minute fields in FLIGHT  are retained for query performance.


4\. All the tables in our schema are in BCNF since all functional dependencies have a candidate key on the left hand side, except FLIGHT. In FLIGHT, DistanceMiles and delay-minute fields are intentionally denormalized to optimize common queries. A ROUTE table would remove the distance dependency if strict BCNF were required.

