CREATE TABLE loan_balance_snapshots (
    owner TEXT NOT NULL REFERENCES demo_users(id) ON DELETE CASCADE,
    session_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    balance_as_of TEXT NOT NULL,
    current_balance_paise INTEGER NOT NULL CHECK(current_balance_paise >= 0),
    PRIMARY KEY(owner,session_id,revision)
);
CREATE TRIGGER immutable_loan_balance
BEFORE UPDATE ON loan_balance_snapshots
BEGIN
    SELECT RAISE(ABORT,'Balance snapshots are immutable');
END;
