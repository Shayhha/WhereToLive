-- The typical year of a few countries: average temperature and rain per month.
--   countries  list of ISO codes. They are cast to CHAR(3), the type of the column, because
--              PostgreSQL cannot use the primary key to compare it with TEXT.
--   year       the average covers the 10 years up to this one
SELECT c.iso3, c.name AS country, m.month,
       ROUND(AVG(m.temperature), 1) AS temperature,
       ROUND(AVG(m.rainfall), 0)    AS rainfall
FROM Climate m
JOIN Country c ON c.iso3 = m.iso3
WHERE m.iso3 = ANY(%(countries)s::char(3)[])
  AND m.year BETWEEN %(year)s - 9 AND %(year)s
GROUP BY c.iso3, m.month
ORDER BY c.name, m.month;
