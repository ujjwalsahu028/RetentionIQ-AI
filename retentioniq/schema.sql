PRAGMA foreign_keys=ON;
CREATE TABLE customers(customer_id INTEGER PRIMARY KEY, alias TEXT NOT NULL,
 signup_date TEXT NOT NULL, region TEXT NOT NULL, age_group TEXT NOT NULL, channel TEXT NOT NULL);
CREATE TABLE plans(plan_id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
 fee_cents INTEGER NOT NULL CHECK(fee_cents>0));
CREATE TABLE subscriptions(customer_id INTEGER PRIMARY KEY REFERENCES customers,
 plan_id INTEGER NOT NULL REFERENCES plans, contract TEXT NOT NULL CHECK(contract IN ('monthly','annual')),
 auto_renew INTEGER NOT NULL CHECK(auto_renew IN (0,1)), method TEXT NOT NULL);
CREATE TABLE billing(customer_id INTEGER REFERENCES subscriptions, month TEXT,
 PRIMARY KEY(customer_id,month)) WITHOUT ROWID;
CREATE TABLE payments(customer_id INTEGER, month TEXT, attempt INTEGER CHECK(attempt IN (1,2)), payment_date TEXT NOT NULL, paid_cents INTEGER NOT NULL CHECK(paid_cents>=0),
 PRIMARY KEY(customer_id,month,attempt),
 FOREIGN KEY(customer_id,month) REFERENCES billing) WITHOUT ROWID;
CREATE TABLE usage_events(customer_id INTEGER, month TEXT, event_date TEXT NOT NULL, active_days INTEGER NOT NULL CHECK(active_days>=0), logins INTEGER NOT NULL CHECK(logins>=active_days), minutes INTEGER NOT NULL CHECK(minutes>=0),
 PRIMARY KEY(customer_id,month),
 FOREIGN KEY(customer_id,month) REFERENCES billing) WITHOUT ROWID;
CREATE TABLE support_tickets(customer_id INTEGER, month TEXT, created_date TEXT NOT NULL, resolved_date TEXT, category TEXT NOT NULL, severity INTEGER NOT NULL CHECK(severity BETWEEN 1 AND 3), satisfaction INTEGER NOT NULL CHECK(satisfaction BETWEEN 1 AND 5),
 PRIMARY KEY(customer_id,month),
 FOREIGN KEY(customer_id,month) REFERENCES billing) WITHOUT ROWID;
CREATE TABLE interruptions(customer_id INTEGER, month TEXT, event_date TEXT NOT NULL, outage_minutes INTEGER NOT NULL CHECK(outage_minutes>0),
 PRIMARY KEY(customer_id,month),
 FOREIGN KEY(customer_id,month) REFERENCES billing) WITHOUT ROWID;
CREATE TABLE cancellations(customer_id INTEGER, month TEXT, cancelled TEXT NOT NULL, reason TEXT NOT NULL,
 PRIMARY KEY(customer_id),
 FOREIGN KEY(customer_id,month) REFERENCES billing) WITHOUT ROWID;
CREATE INDEX billing_month ON billing(month,customer_id);
CREATE INDEX cancellation_date ON cancellations(cancelled);
CREATE INDEX signup ON customers(signup_date);
CREATE VIEW customer_360 AS
 SELECT c.*, s.contract, s.auto_renew, s.method, p.name AS plan, p.fee_cents,
 cancelled AS end_date, CASE WHEN cancelled IS NULL THEN 'active' ELSE 'cancelled' END AS status
 FROM customers c JOIN subscriptions s USING(customer_id) JOIN plans p USING(plan_id)
 LEFT JOIN cancellations USING(customer_id);
CREATE VIEW invoices AS
 SELECT customer_id,month,sum(paid_cents) cash,count(*) attempts,sum(paid_cents=0) failures
 FROM payments GROUP BY customer_id,month;
