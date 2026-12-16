CREATE VIEW monthly_kpis AS
WITH totals AS (
 SELECT b.month, count(*) served, sum(signup_date<b.month) opening,
 sum(signup_date<b.month AND x.customer_id IS NOT NULL) lost,
 sum(x.customer_id IS NULL) active,
 sum(CASE WHEN x.customer_id IS NULL THEN fee_cents ELSE 0 END) mrr_cents,
 avg(CASE WHEN x.customer_id IS NULL THEN
 julianday(date(b.month,'+1 month'))-julianday(signup_date) END) tenure_days,
 sum(cash) cash_cents, sum(failures) failures, sum(attempts) attempts,
 count(t.customer_id) tickets, count(x.customer_id) exits
 FROM billing b JOIN customers USING(customer_id)
 JOIN subscriptions USING(customer_id) JOIN plans USING(plan_id)
 JOIN invoices USING(customer_id,month)
 LEFT JOIN support_tickets t USING(customer_id,month)
 LEFT JOIN cancellations x USING(customer_id,month)
 GROUP BY b.month)
SELECT *, sum(exits) OVER(ORDER BY month) churned,
 active+sum(exits) OVER(ORDER BY month) customers,
 1.0*lost/opening churn_rate, 1.0*(opening-lost)/opening retention,
 1.0*cash_cents/served arpc_cents, 1.0*failures/attempts failure_rate,
 1.0*tickets/served ticket_frequency FROM totals;
CREATE VIEW cohort_retention AS
WITH cohorts AS (SELECT signup_date,count(*) n FROM customers GROUP BY signup_date),
calendar AS (SELECT DISTINCT month FROM billing),
remaining AS (
 SELECT signup_date,b.month,count(*) survivors FROM billing b JOIN customers USING(customer_id)
 LEFT JOIN cancellations x USING(customer_id,month)
 WHERE x.customer_id IS NULL GROUP BY signup_date,b.month)
SELECT signup_date,month,n,coalesce(survivors,0) retained,1.0*coalesce(survivors,0)/n retention
FROM cohorts JOIN calendar ON month>=signup_date LEFT JOIN remaining USING(signup_date,month);
