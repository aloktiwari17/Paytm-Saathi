CREATE TABLE claim_files (
 owner TEXT NOT NULL,
 kind TEXT NOT NULL DEFAULT 'claim' CHECK(kind='claim'),
 claim_id TEXT NOT NULL,
 slot TEXT NOT NULL CHECK(slot IN ('incident_photo','medical_bill')),
 media TEXT NOT NULL,
 size INTEGER NOT NULL CHECK(size BETWEEN 1 AND 5242880),
 ciphertext BLOB NOT NULL,
 PRIMARY KEY(owner,claim_id,slot),
 FOREIGN KEY(owner,kind,claim_id) REFERENCES documents(owner,kind,id) ON DELETE CASCADE
);
