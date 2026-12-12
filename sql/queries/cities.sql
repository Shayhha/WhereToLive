-- Find cities by rent, and what is left of an average salary after rent, utilities and internet.
--   max_rent          highest monthly rent in the city centre, or NULL
--   iso3              one country, or NULL
--   only_enough_data  TRUE hides cities where few people reported prices
--   name              part of a city name, in any case, or NULL
--
-- left_over is NULL when one of the four prices is missing. Those cities come last.
-- A borough shows the city it belongs to: City is joined with itself, once as the borough and
-- once as the whole city. The outer join keeps the cities that belong to no other.
SELECT t.city_id, t.name AS city, whole.name AS part_of, c.name AS country,
       t.rent_center, t.rent_outside, t.salary, t.utilities, t.internet, t.meal, t.transport_ticket,
       t.salary - t.rent_center - t.utilities - t.internet AS left_over,
       t.enough_data
FROM City t
JOIN Country c ON c.iso3 = t.iso3
LEFT OUTER JOIN City whole ON whole.city_id = t.part_of
WHERE (%(max_rent)s::numeric IS NULL OR t.rent_center <= %(max_rent)s::numeric)
  AND (%(iso3)s::char(3) IS NULL     OR t.iso3 = %(iso3)s::char(3))
  AND (t.enough_data OR NOT %(only_enough_data)s::boolean)
  AND (%(name)s::text IS NULL       OR POSITION(LOWER(%(name)s::text) IN LOWER(t.name)) > 0)
ORDER BY left_over DESC NULLS LAST, t.rent_center, t.name
LIMIT 100;
