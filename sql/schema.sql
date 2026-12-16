PRAGMA foreign_keys = ON;
CREATE TABLE room(id TEXT PRIMARY KEY, name TEXT NOT NULL, reset INTEGER NOT NULL CHECK(reset>=0)) STRICT;
CREATE TABLE package(id TEXT PRIMARY KEY, name TEXT NOT NULL, shoot INTEGER NOT NULL CHECK(shoot>0),
    edit INTEGER NOT NULL CHECK(edit>0)) STRICT;
CREATE TABLE orders(id TEXT PRIMARY KEY, room TEXT NOT NULL REFERENCES room(id),
    pack TEXT NOT NULL REFERENCES package(id), start INTEGER NOT NULL CHECK(start>=0),
    frames INTEGER NOT NULL CHECK(frames>0), copies INTEGER NOT NULL CHECK(copies>=0),
    due INTEGER NOT NULL CHECK(due>start AND due<=1200)) STRICT;
CREATE TABLE decision(engine TEXT NOT NULL CHECK(engine IN ('python','java')),
    id TEXT NOT NULL REFERENCES orders(id), status TEXT NOT NULL CHECK(status IN ('OK','HOURS','LATE','BUSY')),
    ready INTEGER, PRIMARY KEY(engine,id),
    CHECK((status='OK' AND ready IS NOT NULL AND ready BETWEEN 540 AND 1200)
          OR (status!='OK' AND ready IS NULL))) STRICT;
CREATE TABLE operation(engine TEXT NOT NULL, id TEXT NOT NULL, resource TEXT NOT NULL,
    start INTEGER NOT NULL CHECK(start>=540), finish INTEGER NOT NULL CHECK(finish>start AND finish<=1200),
    PRIMARY KEY(engine,id,resource), FOREIGN KEY(engine,id) REFERENCES decision(engine,id)) STRICT;
CREATE TRIGGER check_due BEFORE INSERT ON decision
WHEN NEW.ready > (SELECT due FROM orders WHERE id=NEW.id)
BEGIN SELECT RAISE(ABORT,'deadline missed'); END;
CREATE TRIGGER check_slot BEFORE INSERT ON operation BEGIN
    SELECT RAISE(ABORT,'invalid operation') WHERE NOT EXISTS (
        SELECT 1 FROM decision d JOIN orders o ON d.id=o.id
        WHERE d.engine=NEW.engine AND d.id=NEW.id AND d.status='OK'
        AND NEW.resource IN ('room-' || o.room, 'edit', 'print'));
    SELECT RAISE(ABORT,'overlap') WHERE EXISTS (
        SELECT 1 FROM operation WHERE engine=NEW.engine AND resource=NEW.resource
        AND start<NEW.finish AND NEW.start<finish);
END;
