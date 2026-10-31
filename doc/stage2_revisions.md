# Stage 2 Revisions
You can see our explanation changes in PT1 Stage 2 CS 411-Revised.pdf and the diagram changes in Revised_Diagram.pdf.
## Comment 1 (-1): Junction tables modeled as entities in the conceptual diagram
> "FLIGHT_DELAY and AIRPORT_WEATHER_STATION are relational junction tables for many-to-many relationships. In the conceptual diagram, these should be modeled as the FLIGHT-DELAY_TYPE and AIRPORT-WEATHER_STATION many-to-many relationships, with the relationship attributes attached to those relationships."

**What we changed:**
- **Diagram:** Removed the FLIGHT_DELAY and AIRPORT_WEATHER_STATION entity boxes. Replaced them with two many-to-many relationships: "HAS DELAY" between FLIGHT and DELAY_TYPE, with DelayMinutes as its relationship attribute, and "ASSOCIATED WITH" between AIRPORT and WEATHER_STATION, with DistanceMiles and IsPrimary as its relationship attributes.
- **Descriptions:** Removed FLIGHT_DELAY and AIRPORT_WEATHER_STATION from the Entities section and described them under Relationships as M:N relationships with their attributes. Added a "Mapping to the relational schema" paragraph explaining that these two relationships become the junction tables FLIGHT_DELAY and AIRPORT_WEATHER_STATION in the relational schema.

## Comment 2 (-0.5): Foreign keys in the conceptual diagram
> "The conceptual diagram includes foreign keys. Foreign keys belong to the relational schema, not the conceptual ER/UML diagram."

**What we changed:**
- **Diagram:** Removed all foreign key attributes from the entities (for example AirlineID, OriginAirportID, and DestinationAirportID from FLIGHT, and UserID and the airport/airline IDs from SAVED_ROUTE). These links are now shown only as relationship lines with multiplicities.
- **Descriptions:** Rewrote the relationship descriptions to talk about cardinality and participation instead of where foreign keys sit. Foreign keys are now only mentioned in the "Mapping to the relational schema" paragraph.

## Comment 3 (-2.5): Normalization did not follow the procedure from class
> "The normalization process does not follow the procedure covered in class. You should identify the functional dependencies, find a minimal basis, and use those dependencies to construct or verify the 3NF/BCNF decomposition. The current 1NF/2NF/3NF summary does not demonstrate that process."

**What we changed:** Replaced the old 1NF/2NF/3NF summary in Section 3 with the full procedure:
- **3.1:** Listed the functional dependencies for every relation.
- **3.2:** Computed the minimal basis in three steps (singleton right sides, removing extraneous left-side attributes, removing redundant FDs), ending with 52 FDs.
- **3.3:** Found candidate keys for each relation using attribute closures.
- **3.4:** Used 3NF synthesis on the minimal basis to build the decomposition.
- **3.5:** Verified that every relation in the decomposition is in BCNF.
- **3.6 and Section 4:** Explained that FLIGHT intentionally keeps DistanceMiles, DepartureDelayMinutes, and ArrivalDelayMinutes for query performance, named the functional dependencies this violates, and described the fully normalized alternative (ROUTE, DEPARTURE_DELAY, ARRIVAL_DELAY).

The relational schema and DDL did not change.
