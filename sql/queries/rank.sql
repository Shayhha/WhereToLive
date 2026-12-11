-- Rank countries by what matters to the user.
--   weights    importance per indicator, such as {"happiness": 5, "homicide_rate": 3}
--   year
--   region_id  show only this region, or NULL for all. Ranks stay world ranks.
--
-- Points are the share of ranked countries that a country is at least as good as, 0 to 100.
WITH weight AS (
  SELECT key AS indicator, value::numeric AS importance
  FROM jsonb_each_text(%(weights)s::jsonb)
  WHERE value::numeric > 0
),
chosen AS (
  SELECT y.iso3, y.indicator, y.value, y.higher_is_better, w.importance
  FROM YearlyValue y
  JOIN weight w ON w.indicator = y.indicator
  WHERE y.year = %(year)s
),
complete AS (  -- only countries that have every chosen indicator
  SELECT iso3
  FROM chosen
  GROUP BY iso3
  HAVING COUNT(*) = (SELECT COUNT(*) FROM weight)
),
points AS (
  SELECT iso3, indicator, value, importance,
         100 * CUME_DIST() OVER (
           PARTITION BY indicator
           ORDER BY CASE WHEN higher_is_better THEN value ELSE -value END
         ) AS points
  FROM chosen
  JOIN complete USING (iso3)
),
score AS (
  SELECT iso3,
         SUM(importance * points) / SUM(importance) AS score,
         jsonb_object_agg(indicator, jsonb_build_object(
           'value', value, 'points', ROUND(points::numeric, 1))) AS details
  FROM points
  GROUP BY iso3
),
ranked AS (
  SELECT RANK() OVER (ORDER BY score DESC) AS rank, iso3, score, details
  FROM score
)
SELECT k.rank, c.iso3, c.name AS country, r.name AS region,
       ROUND(k.score::numeric, 1) AS score, k.details
FROM ranked k
JOIN Country c ON c.iso3 = k.iso3
JOIN Region r ON r.region_id = c.region_id
WHERE %(region_id)s::int IS NULL OR r.region_id = %(region_id)s::int
ORDER BY k.rank, c.name;
