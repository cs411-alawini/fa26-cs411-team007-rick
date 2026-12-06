-- Run while all FLIGHT writers are stopped.
-- Re-running rebuilds only the derived table; it does not delete FLIGHT rows.
USE flight_analytics_db;
DROP TRIGGER IF EXISTS trg_flight_after_insert;
DROP TRIGGER IF EXISTS trg_flight_after_update;
DROP TRIGGER IF EXISTS trg_flight_after_delete;
CREATE TABLE IF NOT EXISTS ROUTE_STATS (
    OriginAirportID INT NOT NULL,
    DestinationAirportID INT NOT NULL,
    TotalFlights BIGINT NOT NULL DEFAULT 0,
    DelayedFlights BIGINT NOT NULL DEFAULT 0,
    CancelledFlights BIGINT NOT NULL DEFAULT 0,
    PRIMARY KEY (OriginAirportID, DestinationAirportID),
    FOREIGN KEY (OriginAirportID) REFERENCES AIRPORT(AirportID),
    FOREIGN KEY (DestinationAirportID) REFERENCES AIRPORT(AirportID)
) ENGINE=InnoDB;
START TRANSACTION;
DELETE FROM ROUTE_STATS;
INSERT INTO ROUTE_STATS (OriginAirportID, DestinationAirportID, TotalFlights, DelayedFlights, CancelledFlights)
SELECT OriginAirportID, DestinationAirportID, COUNT(*),
       SUM(CASE WHEN Cancelled = 0 AND ArrivalDelayMinutes >= 15 THEN 1 ELSE 0 END),
       SUM(CASE WHEN Cancelled = 1 THEN 1 ELSE 0 END)
FROM FLIGHT GROUP BY OriginAirportID, DestinationAirportID;
COMMIT;

DELIMITER $$
CREATE TRIGGER trg_flight_after_insert AFTER INSERT ON FLIGHT FOR EACH ROW
BEGIN
    DECLARE v_delayed INT DEFAULT 0;
    IF NEW.Cancelled = 0 AND NEW.ArrivalDelayMinutes >= 15 THEN
        SET v_delayed = 1;
    END IF;
    INSERT INTO ROUTE_STATS (OriginAirportID, DestinationAirportID, TotalFlights, DelayedFlights, CancelledFlights) VALUES (NEW.OriginAirportID, NEW.DestinationAirportID, 1, v_delayed, COALESCE(NEW.Cancelled, 0))
    ON DUPLICATE KEY UPDATE TotalFlights = TotalFlights + 1,
        DelayedFlights = DelayedFlights + v_delayed,
        CancelledFlights = CancelledFlights + COALESCE(NEW.Cancelled, 0);
END$$

CREATE TRIGGER trg_flight_after_delete AFTER DELETE ON FLIGHT FOR EACH ROW
BEGIN
    DECLARE v_delayed INT DEFAULT 0;
    IF OLD.Cancelled = 0 AND OLD.ArrivalDelayMinutes >= 15 THEN
        SET v_delayed = 1;
    END IF;
    UPDATE ROUTE_STATS SET TotalFlights = TotalFlights - 1,
        DelayedFlights = DelayedFlights - v_delayed,
        CancelledFlights = CancelledFlights - COALESCE(OLD.Cancelled, 0)
    WHERE OriginAirportID = OLD.OriginAirportID AND DestinationAirportID = OLD.DestinationAirportID;
    DELETE FROM ROUTE_STATS WHERE OriginAirportID = OLD.OriginAirportID
        AND DestinationAirportID = OLD.DestinationAirportID AND TotalFlights = 0;
END$$

CREATE TRIGGER trg_flight_after_update AFTER UPDATE ON FLIGHT FOR EACH ROW
BEGIN
    DECLARE v_old_delayed INT DEFAULT 0;
    DECLARE v_new_delayed INT DEFAULT 0;
    IF OLD.Cancelled = 0 AND OLD.ArrivalDelayMinutes >= 15 THEN SET v_old_delayed = 1; END IF;
    IF NEW.Cancelled = 0 AND NEW.ArrivalDelayMinutes >= 15 THEN SET v_new_delayed = 1; END IF;
    IF OLD.OriginAirportID = NEW.OriginAirportID AND OLD.DestinationAirportID = NEW.DestinationAirportID THEN
        UPDATE ROUTE_STATS SET DelayedFlights = DelayedFlights - v_old_delayed + v_new_delayed,
            CancelledFlights = CancelledFlights - COALESCE(OLD.Cancelled, 0) + COALESCE(NEW.Cancelled, 0)
        WHERE OriginAirportID = OLD.OriginAirportID AND DestinationAirportID = OLD.DestinationAirportID;
    ELSE
        UPDATE ROUTE_STATS SET TotalFlights = TotalFlights - 1,
            DelayedFlights = DelayedFlights - v_old_delayed,
            CancelledFlights = CancelledFlights - COALESCE(OLD.Cancelled, 0)
        WHERE OriginAirportID = OLD.OriginAirportID AND DestinationAirportID = OLD.DestinationAirportID;
        DELETE FROM ROUTE_STATS WHERE OriginAirportID = OLD.OriginAirportID
            AND DestinationAirportID = OLD.DestinationAirportID AND TotalFlights = 0;
        INSERT INTO ROUTE_STATS (OriginAirportID, DestinationAirportID, TotalFlights, DelayedFlights, CancelledFlights) VALUES (NEW.OriginAirportID, NEW.DestinationAirportID, 1, v_new_delayed, COALESCE(NEW.Cancelled, 0))
        ON DUPLICATE KEY UPDATE TotalFlights = TotalFlights + 1,
            DelayedFlights = DelayedFlights + v_new_delayed,
            CancelledFlights = CancelledFlights + COALESCE(NEW.Cancelled, 0);
    END IF;
END$$
DELIMITER ;