-- The leading country of a region in every year, for one indicator.
--   iso3       a country; its region is used
--   indicator
--
-- Finding the best value is easy; this finds the witness, the country that has it (Lecture 3).
-- signed_value makes "best" the lowest value where lower is better, such as homicides.
-- YearlyValue leaves out missing values, so >= ALL is never unknown, except for population:
-- its signed_value is NULL, because no value is better, so it has no leader. Two countries tied
-- for the lead are both returned.
SELECT y.year, c.iso3, c.name AS country, y.value
FROM YearlyValue y
JOIN Country c ON c.iso3 = y.iso3
WHERE y.indicator = %(indicator)s
  AND c.region_id = (SELECT region_id FROM Country WHERE iso3 = %(iso3)s)
  AND y.signed_value >= ALL (
        SELECT y2.signed_value
        FROM YearlyValue y2
        JOIN Country c2 ON c2.iso3 = y2.iso3
        WHERE y2.indicator = %(indicator)s
          AND y2.year = y.year
          AND c2.region_id = c.region_id)
ORDER BY y.year, c.name;
