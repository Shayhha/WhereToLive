-- The countries that rank.sql cannot rank, with the indicators they lack.
-- Same parameters as rank.sql.
SELECT c.iso3, c.name AS country, r.name AS region,
       ARRAY_AGG(w.indicator ORDER BY w.indicator) AS missing
FROM Country c
JOIN Region r ON r.region_id = c.region_id
CROSS JOIN jsonb_each_text(%(weights)s::jsonb) AS w(indicator, importance)
WHERE w.importance::numeric > 0
  AND w.indicator <> 'population'  -- shown, but never ranked, as in rank.sql
  AND (%(region_id)s::int IS NULL OR r.region_id = %(region_id)s::int)
  AND NOT EXISTS (
    SELECT 1
    FROM YearlyValue y
    WHERE y.iso3 = c.iso3 AND y.year = %(year)s AND y.indicator = w.indicator
  )
GROUP BY c.iso3, c.name, r.name
ORDER BY c.name;
