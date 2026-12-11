-- Find cities by rent, and what is left of an average salary after rent, utilities and internet.
--   max_rent          highest monthly rent in the city centre, or NULL
--   iso3              one country, or NULL
--   only_enough_data  TRUE hides cities where few people reported prices
--
-- left_over is NULL when one of the four prices is missing. Those cities come last.
SELECT t.city_id, t.name AS city, c.name AS country,
       t.rent_center, t.rent_outside, t.salary, t.utilities, t.internet, t.meal, t.transport_ticket,
       t.salary - t.rent_center - t.utilities - t.internet AS left_over,
       t.enough_data
FROM City t
JOIN Country c ON c.iso3 = t.iso3
WHERE (%(max_rent)s::numeric IS NULL OR t.rent_center <= %(max_rent)s::numeric)
  AND (%(iso3)s::char(3) IS NULL     OR t.iso3 = %(iso3)s::char(3))
  AND (t.enough_data OR NOT %(only_enough_data)s::boolean)
ORDER BY left_over DESC NULLS LAST, t.rent_center, t.name
LIMIT 100;
