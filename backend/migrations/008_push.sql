CREATE TABLE push_devices (
 token TEXT PRIMARY KEY,
 owner TEXT NOT NULL REFERENCES demo_users(id) ON DELETE CASCADE,
 language TEXT NOT NULL CHECK(language IN ('en','hi','mr','hinglish')),
 UNIQUE(owner,token)
);
CREATE TABLE push_queue (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 owner TEXT NOT NULL,
 token TEXT NOT NULL,
 topic TEXT NOT NULL,
 attempts INTEGER NOT NULL DEFAULT 0,
 due INTEGER NOT NULL DEFAULT (unixepoch()),
 created INTEGER NOT NULL DEFAULT (unixepoch()),
 FOREIGN KEY(owner,token) REFERENCES push_devices(owner,token) ON DELETE CASCADE
);
CREATE INDEX push_due ON push_queue(due);
CREATE TRIGGER notify_insurance AFTER UPDATE OF body ON documents
WHEN NEW.kind='claim' AND json_extract(OLD.body,'$.status') IS NOT json_extract(NEW.body,'$.status')
BEGIN
 INSERT INTO push_queue(owner,token,topic)
 SELECT owner,token,'insurance' FROM push_devices WHERE owner=NEW.owner;
END;
CREATE TRIGGER notify_fraud AFTER UPDATE OF body ON tickets
WHEN json_extract(OLD.body,'$.state') IS NOT json_extract(NEW.body,'$.state')
BEGIN
 INSERT INTO push_queue(owner,token,topic)
 SELECT owner,token,'fraud' FROM push_devices WHERE owner=NEW.owner;
END;
CREATE TRIGGER notify_loan AFTER UPDATE OF body ON loan_documents
WHEN json_extract(OLD.body,'$.state') IS NOT json_extract(NEW.body,'$.state')
BEGIN
 INSERT INTO push_queue(owner,token,topic)
 SELECT owner,token,'loan' FROM push_devices WHERE owner=NEW.owner;
END;
