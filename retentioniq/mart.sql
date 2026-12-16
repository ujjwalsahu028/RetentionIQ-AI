-- One row per served customer-month. Reduce retries before joining.
WITH paid AS (
 SELECT customer_id,month,sum(paid_cents) cash_cents,count(*) attempts,
        sum(paid_cents=0) failures
 FROM payments WHERE payment_date<=:cutoff AND month<=:cutoff
 GROUP BY customer_id,month
), facts AS (
 SELECT b.customer_id,b.month,c.signup_date,c.region,c.channel,p.name plan,
        s.contract,s.method,p.fee_cents,v.cash_cents,v.attempts,v.failures,
        u.active_days,u.logins,u.minutes,t.satisfaction,
        t.customer_id IS NOT NULL ticket, coalesce(t.severity=3,0) complaint,
        i.customer_id IS NOT NULL outage,x.cancelled,
        x.customer_id IS NOT NULL exited, c.signup_date<b.month opening,
        cast(julianday(b.month)-julianday(c.signup_date) AS INT) age_days
 FROM billing b JOIN customers c USING(customer_id)
 JOIN subscriptions s USING(customer_id) JOIN plans p USING(plan_id)
 JOIN paid v USING(customer_id,month)
 JOIN usage_events u USING(customer_id,month)
 LEFT JOIN support_tickets t ON t.customer_id=b.customer_id AND t.month=b.month
      AND t.created_date<=:cutoff
 LEFT JOIN interruptions i ON i.customer_id=b.customer_id AND i.month=b.month
      AND i.event_date<=:cutoff
 LEFT JOIN cancellations x ON x.customer_id=b.customer_id AND x.month=b.month
      AND x.cancelled<=:cutoff
 WHERE b.month<=:cutoff AND u.event_date<=:cutoff AND c.signup_date<=:cutoff
 AND (:region IS NULL OR c.region=:region) AND (:plan IS NULL OR p.name=:plan)
)
SELECT *, fee_cents*(1-exited) mrr_cents,
 CASE WHEN age_days<90 THEN 'under 90d' WHEN age_days<365 THEN '90-364d' ELSE '365d+' END tenure,
 CASE WHEN lag(active_days) OVER w<8 THEN 'low'
      WHEN lag(active_days) OVER w>=20 THEN 'high' ELSE 'medium' END engagement,
 CASE WHEN lag(outage) OVER w=1 THEN 'interruption' ELSE 'none' END service,
 CASE WHEN lag(failures) OVER w>0 THEN 'decline' ELSE 'none' END payment_history,
 CASE sum(ticket) OVER (PARTITION BY customer_id ORDER BY month ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING)
      WHEN 0 THEN 'none' WHEN 1 THEN 'one' ELSE 'two or more' END support
FROM facts WINDOW w AS (PARTITION BY customer_id ORDER BY month)
