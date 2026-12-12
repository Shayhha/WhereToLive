-- The countries that rank.sql cannot rank, with the indicators they lack.
-- Same parameters as rank.sql. rank.sql allows one missing indicator when two or more are
-- chosen, so these are the countries that lack more than that.
WITH weight AS (
  SELECT key AS indicator
  FROM jsonb_each_text(%(weights)s::jsonb)
  WHERE value::numeric > 0 AND key <> 'population'  -- shown, but never ranked, as in rank.sql
),
lacking AS (
  SELECT c.iso3, w.indicator
  FROM Country c
  CROSS JOIN weight w
  WHERE NOT EXISTS (
    SELECT 1
    FROM YearlyValue y
    WHERE y.iso3 = c.iso3 AND y.year = %(year)s AND y.indicator = w.indicator
  )
)
SELECT c.iso3, c.name AS country, r.name AS region,
       ARRAY_AGG(l.indicator ORDER BY l.indicator) AS missing
FROM lacking l
JOIN Country c ON c.iso3 = l.iso3
JOIN Region r ON r.region_id = c.region_id
WHERE %(region_id)s::int IS NULL OR r.region_id = %(region_id)s::int
GROUP BY c.iso3, c.name, r.name
HAVING COUNT(*) > (SELECT LEAST(COUNT(*) - 1, 1) FROM weight)
ORDER BY c.name;
