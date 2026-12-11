-- Every country with its region and how many cities it has, also when it has none.
--
-- The outer join keeps a country without cities, with NULLs in place of a city. COUNT(t.city_id)
-- counts only real cities, so such a country gets 0. COUNT(*) would count its row of NULLs and
-- give 1 (empty groups, Lecture 3).
SELECT c.iso3, c.name AS country, r.region_id, r.name AS region,
       COUNT(t.city_id) AS cities
FROM Country c
JOIN Region r ON r.region_id = c.region_id
LEFT OUTER JOIN City t ON t.iso3 = c.iso3
GROUP BY c.iso3, c.name, r.region_id, r.name
ORDER BY c.name;
