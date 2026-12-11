-- One indicator of a country over the years, next to the average of its region.
--   iso3, indicator
--
-- The average covers the countries that have a value in that year, so countries_in_average
-- tells how far it can be trusted. The outer join keeps the years where the country itself
-- has no value: its value is then NULL.
SELECT a.year, mine.value,
       ROUND(a.region_average, 2) AS region_average,
       a.countries AS countries_in_average
FROM (  -- the region's average in each year
  SELECT y.year, AVG(y.value) AS region_average, COUNT(*) AS countries
  FROM YearlyValue y
  JOIN Country c ON c.iso3 = y.iso3
  WHERE y.indicator = %(indicator)s
    AND c.region_id = (SELECT region_id FROM Country WHERE iso3 = %(iso3)s)
  GROUP BY y.year
) a
LEFT OUTER JOIN YearlyValue mine
  ON mine.year = a.year AND mine.iso3 = %(iso3)s AND mine.indicator = %(indicator)s
ORDER BY a.year;
