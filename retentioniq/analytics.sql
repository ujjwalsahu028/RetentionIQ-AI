CREATE UNIQUE INDEX fact_key ON fact(customer_id, month);

CREATE TEMP VIEW monthly AS
WITH RECURSIVE calendar(month) AS (
 SELECT min(month) FROM fact HAVING count(*)>0
 UNION ALL SELECT date(month,'+1 month') FROM calendar,settings
 WHERE date(month,'+1 month')<=cutoff
), observed AS (
 SELECT month,count(*) served,sum(opening) opening,sum(1-opening) acquired,
 sum(exited*opening) lost,sum(exited) exits,sum(1-exited) active,
 sum(mrr_cents) mrr_cents,sum(fee_cents*exited) cancelled_mrr_cents,
 sum(cash_cents) cash_cents,avg(cash_cents) arpu_cents,
 sum(attempts) attempts,sum(failures) failures,sum(ticket) tickets,
 sum(failures>0 AND cash_cents>0) recovered,
 sum(cash_cents=0) unpaid
 FROM fact GROUP BY month),
m AS (
 SELECT month,coalesce(served,0) served,coalesce(opening,0) opening,
 coalesce(acquired,0) acquired,coalesce(lost,0) lost,coalesce(exits,0) exits,
 coalesce(active,0) active,coalesce(mrr_cents,0) mrr_cents,
 coalesce(cancelled_mrr_cents,0) cancelled_mrr_cents,coalesce(cash_cents,0) cash_cents,
 arpu_cents,coalesce(attempts,0) attempts,coalesce(failures,0) failures,
 coalesce(tickets,0) tickets,coalesce(recovered,0) recovered,coalesce(unpaid,0) unpaid
 FROM calendar LEFT JOIN observed USING(month))
SELECT *, sum(acquired) OVER w customers,sum(exits) OVER w churned,
 1.0*lost/opening churn_rate,1.0*(opening-lost)/opening retention,
 1.0*failures/attempts failure_rate, acquired-lag(acquired) OVER w acquisition_change
FROM m WINDOW w AS (ORDER BY month);

CREATE TEMP TABLE profiles AS
WITH totals AS (
 SELECT customer_id,region,channel,plan,contract,method,signup_date,fee_cents,
 max(cancelled) cancelled,sum(exited) ever_churned,count(*) months_served,
 sum(attempts) payment_attempts,sum(attempts-failures) successful_payments,
 sum(failures) failures,sum(cash_cents) value_cents,avg(cash_cents) avg_monthly_cents,
 avg(active_days) avg_active_days,avg(logins) avg_logins,sum(minutes) usage_minutes,
 sum(ticket) tickets,sum(complaint) complaints,avg(complaint) complaint_frequency,
 avg(satisfaction) satisfaction,sum(outage) interruptions
 FROM fact GROUP BY customer_id)
SELECT cutoff AS as_of,t.*,
 cast(julianday(coalesce(cancelled,cutoff))-julianday(signup_date)+1 AS INT) tenure_days,
 CASE WHEN ever_churned=1 THEN 'cancelled' ELSE 'active' END status,
 CASE WHEN avg_active_days<8 THEN 'low' WHEN avg_active_days>=20 THEN 'high' ELSE 'medium' END engagement,
 1.0*value_cents/sum(value_cents) OVER () revenue_share,
 (1-ever_churned)*fee_cents current_mrr_cents,
 round(value_cents+(1-ever_churned)*fee_cents*0.975*(1-power(0.975,12))/0.025,2) scenario_value_cents
FROM totals t CROSS JOIN settings;
CREATE UNIQUE INDEX profile_key ON profiles(customer_id);

CREATE TEMP VIEW segments AS
SELECT as_of,customer_id,tenure_days<=90 AS new_customer,
 tenure_days>=365 AND engagement!='low' AND failures=0 AS loyal,
 value_cents>=30000 high_value, engagement='low' low_engagement,
 failures>=2 payment_risk, complaints>=1 OR 1.0*tickets/months_served>=0.25 service_issue,
 contract='annual' annual_contract
FROM profiles WHERE ever_churned=0;

CREATE TEMP VIEW revenue AS
WITH r AS (
 SELECT month,plan,region,count(*) served,sum(cash_cents) cash_cents,
 sum(mrr_cents) mrr_cents,sum(fee_cents*exited) cancelled_mrr_cents,
 sum(ticket) tickets,sum(failures) failures,sum(attempts) attempts
 FROM fact GROUP BY month,plan,region)
SELECT *,dense_rank() OVER (PARTITION BY month ORDER BY cash_cents DESC) cash_rank,
 1.0*cash_cents/served arpu_cents,1.0*failures/attempts failure_rate FROM r;

CREATE TEMP VIEW acquisitions AS
SELECT month,channel,count(*) acquired FROM fact WHERE opening=0 GROUP BY month,channel;

CREATE TEMP VIEW cohorts AS
WITH horizons(h) AS (VALUES(1),(3),(6),(12)),
 followup AS (
 SELECT signup_date,h,cutoff,date(signup_date,'+'||(h+1)||' months','-1 day') target,
 cancelled,fee_cents FROM profiles CROSS JOIN horizons CROSS JOIN settings)
SELECT signup_date,h,count(*) cohort_size,target,
 CASE WHEN target<=cutoff THEN sum(cancelled IS NULL OR cancelled>target) END retained,
 CASE WHEN target<=cutoff THEN avg(cancelled IS NULL OR cancelled>target) END retention,
 CASE WHEN target<=cutoff THEN 1.0*sum(fee_cents*(cancelled IS NULL OR cancelled>target))
 /sum(fee_cents) END revenue_retention
FROM followup GROUP BY signup_date,h;
