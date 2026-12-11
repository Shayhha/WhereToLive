-- One indicator of a country over the years, next to the average of its region.
--   iso3, indicator
--
-- The average covers the countries that have a value in that year, so countries_in_average
-- tells how far it can be trusted.
SELECT y.year,
       MAX(y.value) FILTER (WHERE y.iso3 = %(iso3)s) AS value,
       ROUND(AVG(y.value), 2) AS region_average,
       COUNT(*) AS countries_in_average
FROM YearlyValue y
JOIN Country c ON c.iso3 = y.iso3
WHERE y.indicator = %(indicator)s
  AND c.region_id = (SELECT region_id FROM Country WHERE iso3 = %(iso3)s)
GROUP BY y.year
ORDER BY y.year;
