-- Compare a few countries in one year, next to the average of each country's region.
--   countries  list of ISO codes, such as ['ISR', 'PRT']
--   year
--
-- The LEFT JOINs keep an indicator that a country lacks: its value is then NULL.
WITH picked AS (
  SELECT iso3, name, region_id FROM Country WHERE iso3 = ANY(%(countries)s::char(3)[])
),
region_average AS (
  SELECT c.region_id, y.indicator, AVG(y.value) AS value, COUNT(*) AS countries
  FROM YearlyValue y
  JOIN Country c ON c.iso3 = y.iso3
  WHERE y.year = %(year)s AND c.region_id IN (SELECT region_id FROM picked)
  GROUP BY c.region_id, y.indicator
),
indicators AS (
  SELECT DISTINCT indicator FROM region_average
)
SELECT i.indicator, p.iso3, p.name AS country, y.value,
       ROUND(a.value, 2) AS region_average, a.countries AS countries_in_average
FROM picked p
CROSS JOIN indicators i
LEFT JOIN YearlyValue y    ON y.iso3 = p.iso3 AND y.year = %(year)s AND y.indicator = i.indicator
LEFT JOIN region_average a ON a.region_id = p.region_id AND a.indicator = i.indicator
ORDER BY i.indicator, p.name;
